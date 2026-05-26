from typing import AsyncGenerator

from app.data.jurisdictions import JURISDICTIONS
from app.services.llm_client import llm_client

COUNTER_CLAUSE_PROMPT = """You are a legal drafting expert. Generate a fair, balanced replacement clause for the problematic clause provided.

The replacement should:
- Protect the signer's rights
- Be reasonable and industry-standard
- Be written in clear, professional legal language
- Be appropriate for the specified document type and jurisdiction

Return ONLY the replacement clause text. Do not include any preamble, explanation, or formatting."""


async def generate_counter_clause_stream(
    clause_text: str,
    clause_ref: str | None,
    document_type: str,
    jurisdiction: str,
) -> AsyncGenerator[str, None]:
    jurisdiction_data = JURISDICTIONS.get(jurisdiction, JURISDICTIONS["federal_usa"])

    prompt = f"""Document Type: {document_type}
Jurisdiction: {jurisdiction_data['label']}
Active Frameworks: {', '.join(jurisdiction_data['frameworks'])}

Original Clause [{clause_ref or 'Unknown'}]:
{clause_text}

Generate a fair replacement clause."""

    async for chunk in llm_client.generate_stream(
        prompt=prompt,
        system_prompt=COUNTER_CLAUSE_PROMPT,
    ):
        yield chunk
