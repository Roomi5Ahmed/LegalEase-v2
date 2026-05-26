import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, UploadFile, File, Form, Header, HTTPException, BackgroundTasks
from fastapi.responses import StreamingResponse
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import get_db
from app.errors import AppError, ErrorCode, error_response
from app.models.domain import DocumentSession, ClauseFlag, CostItem, AuditLog, RateLimit
from app.models.schemas import (
    UploadResponse,
    AuditStatusResponse,
    AuditResultSchema,
    ClauseFlagSchema,
    CostItemSchema,
    CounterClauseRequest,
    CounterClauseResponse,
    ChatRequest,
    FlagFeedbackRequest,
)
from app.services.ingestion import extract_text
from app.services.audit_engine import run_audit
from app.services.fairness_scorer import calculate_fairness_score
from app.services.cost_extractor import extract_costs
from app.services.jurisdiction_validator import check_jurisdiction_void
from app.services.counter_clause import generate_counter_clause_stream
from app.services.rag_service import rag_service
from app.services.export_service import generate_redline_pdf
from app.services.audit_processor import process_audit
from app.data.jurisdictions import JURISDICTIONS, DOCUMENT_TYPES

router = APIRouter()


def _require_session_token(x_session_token: str | None = Header(None)) -> str:
    if not x_session_token:
        raise HTTPException(status_code=401, detail="Missing X-Session-Token header")
    return x_session_token


async def _check_rate_limit(db: AsyncSession, session_token: str):
    from app.models.domain import RateLimit
    from datetime import date

    result = await db.execute(
        select(RateLimit).where(RateLimit.session_token == session_token)
    )
    rl = result.scalar_one_or_none()

    if rl and rl.last_reset == date.today():
        if rl.audit_count_today >= settings.rate_limit_daily:
            raise AppError(
                code=ErrorCode.RATE_LIMIT_EXCEEDED,
                message="Daily audit limit reached. Try again tomorrow.",
                details={"limit": settings.rate_limit_daily},
                status_code=429,
            )
    elif rl and rl.last_reset != date.today():
        await db.execute(
            update(RateLimit)
            .where(RateLimit.session_token == session_token)
            .values(audit_count_today=1, last_reset=date.today())
        )
    else:
        new_rl = RateLimit(
            session_token=session_token,
            audit_count_today=1,
            last_reset=date.today(),
        )
        db.add(new_rl)

    await db.commit()


@router.post("/upload", response_model=UploadResponse)
async def upload_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    document_type: str = Form(...),
    jurisdiction: str = Form(...),
    db: AsyncSession = Depends(get_db),
    session_token: str = Depends(_require_session_token),
):
    if document_type not in DOCUMENT_TYPES:
        return error_response(AppError(
            code=ErrorCode.INVALID_DOCUMENT_TYPE,
            message=f"Invalid document type '{document_type}'.",
            details={"valid_types": list(DOCUMENT_TYPES.keys())},
            status_code=400,
        ))

    if jurisdiction not in JURISDICTIONS:
        return error_response(AppError(
            code=ErrorCode.INVALID_JURISDICTION,
            message=f"Invalid jurisdiction '{jurisdiction}'.",
            details={"valid_jurisdictions": list(JURISDICTIONS.keys())},
            status_code=400,
        ))

    file_bytes = await file.read()
    if len(file_bytes) > settings.max_file_bytes:
        return error_response(AppError(
            code=ErrorCode.FILE_TOO_LARGE,
            message="Uploaded file exceeds the 10 MB limit.",
            details={"max_bytes": settings.max_file_bytes, "received_bytes": len(file_bytes)},
            status_code=413,
        ))

    raw_text = extract_text(file_bytes, file.filename or "unknown")

    if len(raw_text.strip()) < settings.min_document_chars:
        return error_response(AppError(
            code=ErrorCode.DOCUMENT_TOO_SHORT,
            message="Document is too short to analyze (less than 100 characters of text).",
            status_code=422,
        ))

    session_id = uuid.uuid4()
    session = DocumentSession(
        id=session_id,
        session_token=session_token,
        document_type=document_type,
        jurisdiction=jurisdiction,
        document_name=file.filename or "uploaded_document",
        raw_text=raw_text,
        status="processing",
    )
    db.add(session)

    audit_log = AuditLog(
        session_id=session_id,
        event_type="upload",
        metadata={"filename": file.filename, "document_type": document_type, "jurisdiction": jurisdiction},
    )
    db.add(audit_log)

    await db.commit()

    background_tasks.add_task(process_audit, session_id)

    return UploadResponse(session_id=session_id, status="processing")


@router.get("/audit/{session_id}/status", response_model=AuditStatusResponse)
async def get_audit_status(
    session_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    session_token: str = Depends(_require_session_token),
):
    result = await db.execute(
        select(DocumentSession).where(
            DocumentSession.id == session_id,
            DocumentSession.session_token == session_token,
        )
    )
    session = result.scalar_one_or_none()

    if not session:
        return error_response(AppError(
            code=ErrorCode.SESSION_NOT_FOUND,
            message="Audit session not found.",
            status_code=404,
        ))

    if session.purged_at:
        return error_response(AppError(
            code=ErrorCode.SESSION_EXPIRED,
            message="This session has expired and been purged.",
            status_code=410,
        ))

    return AuditStatusResponse(
        session_id=session.id,
        status=session.status,
        progress_stage=None,
    )


@router.get("/audit/{session_id}", response_model=AuditResultSchema)
async def get_audit_results(
    session_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    session_token: str = Depends(_require_session_token),
):
    result = await db.execute(
        select(DocumentSession).where(
            DocumentSession.id == session_id,
            DocumentSession.session_token == session_token,
        )
    )
    session = result.scalar_one_or_none()

    if not session:
        return error_response(AppError(
            code=ErrorCode.SESSION_NOT_FOUND,
            message="Audit session not found.",
            status_code=404,
        ))

    if session.purged_at:
        return error_response(AppError(
            code=ErrorCode.SESSION_EXPIRED,
            message="This session has expired and been purged.",
            status_code=410,
        ))

    if session.status != "complete":
        return error_response(AppError(
            code=ErrorCode.AUDIT_IN_PROGRESS,
            message="Audit is still in progress.",
            status_code=409,
        ))

    flags_result = await db.execute(
        select(ClauseFlag).where(ClauseFlag.session_id == session_id)
    )
    flags = flags_result.scalars().all()

    costs_result = await db.execute(
        select(CostItem).where(CostItem.session_id == session_id)
    )
    costs = costs_result.scalars().all()

    flag_schemas = [
        ClauseFlagSchema(
            id=f.id,
            clause_text=f.clause_text,
            clause_ref=f.clause_ref,
            flag_type=f.flag_type,
            severity=f.severity,
            plain_english=f.plain_english,
            jurisdiction_void=f.jurisdiction_void,
            counter_clause=f.counter_clause,
            user_accepted=f.user_accepted,
        )
        for f in flags
    ]

    cost_schemas = []
    for c in costs:
        flag_ref = next((f.clause_ref for f in flags if f.id == c.flag_id), None)
        cost_schemas.append(CostItemSchema(
            flag_id=c.flag_id,
            clause_ref=flag_ref,
            penalty_type=c.penalty_type,
            amount=c.amount,
            currency=c.currency,
            trigger_condition=c.trigger_condition,
            worst_case_total=c.amount * c.worst_case_multiplier,
        ))

    exposure = sum(c.worst_case_total for c in cost_schemas)

    return AuditResultSchema(
        session_id=session.id,
        document_name=session.document_name,
        document_type=session.document_type,
        jurisdiction=session.jurisdiction,
        fairness_score=session.fairness_score or 0,
        fairness_grade=session.fairness_grade or "N/A",
        flags=flag_schemas,
        cost_items=cost_schemas,
        estimated_max_exposure=exposure,
    )


@router.post("/audit/{session_id}/counter-clause")
async def generate_counter_clause(
    session_id: uuid.UUID,
    request: CounterClauseRequest,
    db: AsyncSession = Depends(get_db),
    session_token: str = Depends(_require_session_token),
):
    result = await db.execute(
        select(DocumentSession).where(
            DocumentSession.id == session_id,
            DocumentSession.session_token == session_token,
        )
    )
    session = result.scalar_one_or_none()

    if not session:
        return error_response(AppError(
            code=ErrorCode.SESSION_NOT_FOUND,
            message="Audit session not found.",
            status_code=404,
        ))

    async def event_stream():
        full_text = ""
        async for chunk in generate_counter_clause_stream(
            clause_text=request.clause_text,
            clause_ref=request.clause_ref,
            document_type=request.document_type,
            jurisdiction=request.jurisdiction,
        ):
            full_text += chunk
            yield f"data: {chunk}\n\n"

        yield "data: [DONE]\n\n"

        flag_result = await db.execute(
            select(ClauseFlag).where(ClauseFlag.id == request.flag_id)
        )
        flag = flag_result.scalar_one_or_none()
        if flag:
            flag.counter_clause = full_text
            await db.commit()

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "Connection": "keep-alive"},
    )

@router.post("/audit/{session_id}/flags/{flag_id}/accept")
async def accept_flag(
    session_id: uuid.UUID,
    flag_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    session_token: str = Depends(_require_session_token),
):
    result = await db.execute(
        select(DocumentSession).where(
            DocumentSession.id == session_id,
            DocumentSession.session_token == session_token,
        )
    )
    session = result.scalar_one_or_none()
    if not session:
        return error_response(AppError(code=ErrorCode.SESSION_NOT_FOUND, message="Session not found", status_code=404))

    flag_result = await db.execute(
        select(ClauseFlag).where(ClauseFlag.id == flag_id, ClauseFlag.session_id == session_id)
    )
    flag = flag_result.scalar_one_or_none()
    if not flag:
        return error_response(AppError(code=ErrorCode.SESSION_NOT_FOUND, message="Flag not found", status_code=404))

    flag.user_accepted = True
    await db.commit()
    return {"status": "accepted"}

@router.post("/export/{session_id}/redline")
async def export_redline_pdf(
    session_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    session_token: str = Depends(_require_session_token),
):
    result = await db.execute(
        select(DocumentSession).where(
            DocumentSession.id == session_id,
            DocumentSession.session_token == session_token,
        )
    )
    session = result.scalar_one_or_none()

    if not session:
        return error_response(AppError(
            code=ErrorCode.SESSION_NOT_FOUND,
            message="Audit session not found.",
            status_code=404,
        ))

    flags_result = await db.execute(
        select(ClauseFlag).where(
            ClauseFlag.session_id == session_id,
            ClauseFlag.user_accepted == True,
            ClauseFlag.counter_clause.isnot(None),
        )
    )
    accepted_flags = flags_result.scalars().all()

    if not accepted_flags:
        return error_response(AppError(
            code=ErrorCode.EXPORT_FAILED,
            message="No accepted counter-clauses to export.",
            status_code=400,
        ))

    changes = [
        {
            "clause_ref": f.clause_ref or "Unknown",
            "original": f.clause_text,
            "replacement": f.counter_clause,
        }
        for f in accepted_flags
    ]

    pdf_bytes = generate_redline_pdf(
        document_name=session.document_name,
        jurisdiction=session.jurisdiction,
        fairness_before=session.fairness_score or 0,
        fairness_after=None,
        changes=changes,
    )

    from fastapi.responses import Response
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="legalease_redline_{session_id}.pdf"'},
    )


@router.get("/jurisdictions")
async def list_jurisdictions():
    return [
        {"id": k, **v}
        for k, v in JURISDICTIONS.items()
    ]


@router.get("/document-types")
async def list_document_types():
    return [
        {"id": k, **v}
        for k, v in DOCUMENT_TYPES.items()
    ]


@router.post("/feedback/flag")
async def submit_flag_feedback(
    request: FlagFeedbackRequest,
    db: AsyncSession = Depends(get_db),
    session_token: str = Depends(_require_session_token),
):
    from app.models.domain import FlagFeedback

    feedback = FlagFeedback(
        flag_id=request.flag_id,
        session_id=uuid.uuid4(),
        rating=request.rating,
        comment=request.comment,
    )
    db.add(feedback)
    await db.commit()

    return {"status": "ok"}
