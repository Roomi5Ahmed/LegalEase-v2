import json
import uuid

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.routes import router
from app.database import get_db
from app.models.domain import DocumentSession
from app.services.rag_service import rag_service
from app.services.llm_client import llm_client
from app.data.jurisdictions import JURISDICTIONS

ws_router = APIRouter()

CHAT_SYSTEM_PROMPT = """You are a helpful legal document assistant. Answer questions about the provided contract text clearly and concisely in plain English.

Important:
- Base your answers ONLY on the provided contract text
- If the answer is not in the text, say so clearly
- Do not provide legal advice — frame answers as observations about the document
- Cite the relevant section/clause reference when possible"""


@ws_router.websocket("/ws/chat/{session_id}")
async def chat_websocket(websocket: WebSocket, session_id: str, db: AsyncSession = Depends(get_db)):
    await websocket.accept()

    try:
        result = await db.execute(
            select(DocumentSession).where(DocumentSession.id == uuid.UUID(session_id))
        )
        session = result.scalar_one_or_none()

        if not session:
            await websocket.send_json({
                "error": "Session not found",
            })
            await websocket.close()
            return

        jurisdiction_data = JURISDICTIONS.get(session.jurisdiction, JURISDICTIONS["federal_usa"])

        while True:
            data = await websocket.receive_text()
            try:
                payload = json.loads(data)
                question = payload.get("question", "")
            except json.JSONDecodeError:
                question = data

            if not question:
                continue

            sources = rag_service.query(session_id=session_id, question=question)

            context = "\n\n---\n\n".join(s["text"] for s in sources) if sources else "No relevant sections found."

            prompt = f"""Contract Context:
{context}

User Question: {question}

Answer based on the contract context above."""

            full_response = ""
            async for chunk in llm_client.generate_stream(
                prompt=prompt,
                system_prompt=CHAT_SYSTEM_PROMPT,
            ):
                full_response += chunk
                await websocket.send_json({
                    "type": "chunk",
                    "content": chunk,
                })

            source_refs = [{"chunk_index": s["chunk_index"], "text_preview": s["text"][:200]} for s in sources]
            await websocket.send_json({
                "type": "done",
                "sources": source_refs,
            })

    except WebSocketDisconnect:
        pass
    except Exception as e:
        try:
            await websocket.send_json({"error": str(e)})
        except Exception:
            pass
