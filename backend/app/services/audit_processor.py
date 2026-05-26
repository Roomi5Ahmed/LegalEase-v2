import asyncio
import traceback
import uuid

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import async_session
from app.models.domain import DocumentSession, ClauseFlag, CostItem, AuditLog
from app.services.audit_engine import run_audit
from app.services.fairness_scorer import calculate_fairness_score
from app.services.cost_extractor import extract_costs
from app.services.jurisdiction_validator import check_jurisdiction_void
from app.services.rag_service import rag_service


async def process_audit(session_id: uuid.UUID):
    print(f"Starting audit process for session: {session_id}")
    async with async_session() as db:
        result = await db.execute(
            select(DocumentSession).where(DocumentSession.id == session_id)
        )
        session = result.scalar_one_or_none()

        if not session:
            print(f"Session {session_id} not found.")
            return

        try:
            print(f"Running audit engine for {session_id}...")
            await db.execute(
                update(DocumentSession)
                .where(DocumentSession.id == session_id)
                .values(status="processing")
            )
            await db.commit()

            # Hard timeout for the LLM call to prevent infinite hanging
            audit_result = await asyncio.wait_for(
                run_audit(
                    document_text=session.raw_text,
                    document_type=session.document_type,
                    jurisdiction=session.jurisdiction,
                ),
                timeout=60.0,
            )
            print(f"Audit engine completed for {session_id}. Found {len(audit_result.get('flags', []))} flags.")

            flags_data = audit_result.get("flags", [])

            flags = []
            for flag_data in flags_data:
                is_void = check_jurisdiction_void(
                    clause_text=flag_data.get("clause_text", ""),
                    jurisdiction=session.jurisdiction,
                )

                flag = ClauseFlag(
                    session_id=session_id,
                    clause_text=flag_data.get("clause_text", ""),
                    clause_ref=flag_data.get("clause_ref"),
                    flag_type=flag_data.get("flag_type", "other"),
                    severity=flag_data.get("severity", "medium"),
                    plain_english=flag_data.get("plain_english", ""),
                    jurisdiction_void=is_void or flag_data.get("jurisdiction_void", False),
                )
                db.add(flag)
                flags.append(flag)

            await db.flush()
            print(f"Saved {len(flags)} flags to database for {session_id}.")

            score, grade, description = calculate_fairness_score(
                flags=[{
                    "severity": f.severity,
                    "flag_type": f.flag_type,
                } for f in flags],
                total_clauses_estimate=20,
            )
            print(f"Calculated score: {score}, grade: {grade} for {session_id}.")

            await db.execute(
                update(DocumentSession)
                .where(DocumentSession.id == session_id)
                .values(
                    fairness_score=score,
                    fairness_grade=grade,
                    status="complete",
                )
            )

            print(f"Extracting costs for {session_id}...")
            try:
                cost_items = await extract_costs([
                    {
                        "clause_text": f.clause_text,
                        "clause_ref": f.clause_ref,
                        "severity": f.severity,
                    }
                    for f in flags
                ])
                print(f"Extracted {len(cost_items)} cost items for {session_id}.")

                for cost_data in cost_items:
                    matching_flag = next(
                        (f for f in flags if f.clause_ref == cost_data.get("clause_ref")),
                        None,
                    )
                    if matching_flag:
                        cost_item = CostItem(
                            session_id=session_id,
                            flag_id=matching_flag.id,
                            penalty_type=cost_data["penalty_type"],
                            amount=cost_data["amount"],
                            currency=cost_data.get("currency", "USD"),
                            trigger_condition=cost_data["trigger_condition"],
                            worst_case_multiplier=cost_data.get("worst_case_multiplier", 1.0),
                        )
                        db.add(cost_item)
            except Exception as cost_err:
                print(f"Cost extraction failed for {session_id} (non-fatal): {cost_err}")

            await db.commit()
            print(f"Committed audit results for {session_id}.")

            print(f"Indexing document in RAG for {session_id}...")
            success = rag_service.index_document(
                session_id=str(session_id),
                document_text=session.raw_text,
            )
            if success:
                print(f"RAG indexing successful for {session_id}.")
            else:
                print(f"RAG indexing failed for {session_id}.")

            audit_log = AuditLog(
                session_id=session_id,
                event_type="audit_complete",
                event_data={"score": score, "grade": grade, "flag_count": len(flags)},
            )
            db.add(audit_log)
            await db.commit()
            print(f"Audit process completed successfully for {session_id}.")

        except asyncio.TimeoutError:
            print(f"AUDIT TIMEOUT for {session_id}: LLM call took too long.")
            await db.execute(
                update(DocumentSession)
                .where(DocumentSession.id == session_id)
                .values(status="failed")
            )
            await db.commit()
        except Exception as e:
            print(f"AUDIT FAILED for {session_id}: {e}")
            traceback.print_exc()
            await db.execute(
                update(DocumentSession)
                .where(DocumentSession.id == session_id)
                .values(status="failed")
            )
            await db.commit()

            audit_log = AuditLog(
                session_id=session_id,
                event_type="audit_failed",
                event_data={"error": str(e)},
            )
            db.add(audit_log)
            await db.commit()
            print(f"Saved failure log for {session_id}.")
