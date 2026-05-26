from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field


# --- Document Types ---
class DocumentTypeOption(BaseModel):
    id: str
    label: str
    description: str
    quick_prompts: list[str]


# --- Jurisdiction ---
class JurisdictionOption(BaseModel):
    id: str
    label: str
    country: str
    frameworks: list[str]


# --- Upload ---
class UploadResponse(BaseModel):
    session_id: UUID
    status: str


# --- Audit Status ---
class AuditStatusResponse(BaseModel):
    session_id: UUID
    status: str
    progress_stage: Optional[str] = None


# --- Clause Flag ---
class ClauseFlagSchema(BaseModel):
    id: UUID
    clause_text: str
    clause_ref: Optional[str]
    flag_type: str
    severity: str
    plain_english: str
    jurisdiction_void: bool
    counter_clause: Optional[str] = None
    user_accepted: bool = False


# --- Cost Item ---
class CostItemSchema(BaseModel):
    flag_id: UUID
    clause_ref: Optional[str]
    penalty_type: str
    amount: float
    currency: str
    trigger_condition: str
    worst_case_total: float


# --- Audit Result ---
class AuditResultSchema(BaseModel):
    session_id: UUID
    document_name: str
    document_type: str
    jurisdiction: str
    fairness_score: int
    fairness_grade: str
    flags: list[ClauseFlagSchema]
    cost_items: list[CostItemSchema]
    estimated_max_exposure: float


# --- Counter Clause ---
class CounterClauseRequest(BaseModel):
    flag_id: UUID
    clause_text: str
    clause_ref: Optional[str]
    document_type: str
    jurisdiction: str


class CounterClauseResponse(BaseModel):
    flag_id: UUID
    counter_clause: str


# --- Chat ---
class ChatMessage(BaseModel):
    role: str
    content: str
    sources: Optional[list[dict]] = None


class ChatRequest(BaseModel):
    question: str


# --- Feedback ---
class FlagFeedbackRequest(BaseModel):
    flag_id: UUID
    rating: int = Field(ge=1, le=5)
    comment: Optional[str] = None


# --- Error Envelope ---
class ErrorDetail(BaseModel):
    code: str
    message: str
    details: Optional[dict] = None
