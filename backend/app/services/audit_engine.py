import json
from typing import Optional

from app.config import settings
from app.data.jurisdictions import JURISDICTIONS
from app.services.llm_client import llm_client

AUDIT_SYSTEM_PROMPT = """You are an expert legal contract auditor. Analyze the provided contract and identify all potentially problematic clauses.

For each flagged clause, return:
- clause_ref: The section/clause reference (e.g., "Section 4.2", "Clause 11")
- clause_text: The exact text of the clause
- flag_type: One of: hidden_fee, data_selling, auto_renewal, arbitration_waiver, unilateral_change, ip_assignment, non_compete, termination_penalty, liability_waiver, privacy_violation, security_deposit, entry_notice, rent_escalation, kill_fee_absence, unlimited_revisions, other
- severity: One of: critical, high, medium, low
- plain_english: A clear, plain-English explanation of why this clause is problematic and what risk it poses to the signer
- jurisdiction_analysis: Whether this clause may be unenforceable under the specified jurisdiction's legal frameworks

Return ONLY valid JSON in this format:
{
  "flags": [
    {
      "clause_ref": "string or null",
      "clause_text": "string",
      "flag_type": "string",
      "severity": "string",
      "plain_english": "string",
      "jurisdiction_void": boolean
    }
  ]
}

Be thorough but not overly aggressive. Flag genuinely concerning clauses. Do not flag standard, reasonable terms."""


async def run_audit(
    document_text: str,
    document_type: str,
    jurisdiction: str,
) -> dict:
    jurisdiction_data = JURISDICTIONS.get(jurisdiction, JURISDICTIONS["federal_usa"])
    frameworks = ", ".join(jurisdiction_data["frameworks"])

    type_context_map = {
        "apartment_lease": "Focus on: security deposit terms, early termination fees, entry notice requirements, rent escalation clauses, maintenance responsibilities.",
        "employment_contract": "Focus on: non-compete scope & duration, IP assignment breadth, at-will modifications, arbitration waivers, salary change provisions.",
        "saas_tos": "Focus on: data selling policies, unilateral price change rights, service interruption liability, auto-renewal traps, account termination terms.",
        "freelance_agreement": "Focus on: payment terms, kill fee absence, IP ownership, unlimited revision clauses, scope creep provisions.",
        "general": "Focus on: any predatory or one-sided clauses that unfairly disadvantage the signer.",
    }
    type_context = type_context_map.get(document_type, type_context_map["general"])

    prompt = f"""Document Type: {document_type}
Jurisdiction: {jurisdiction_data['label']}
Active Legal Frameworks: {frameworks}

Type-Specific Guidance: {type_context}

--- CONTRACT TEXT ---
{document_text[:50000]}
--- END CONTRACT TEXT ---

Analyze this contract and return all flagged clauses as JSON."""

    response_text = await llm_client.generate(
        prompt=prompt,
        system_prompt=AUDIT_SYSTEM_PROMPT,
        json_mode=True,
    )

    try:
        result = json.loads(response_text)
        return result
    except json.JSONDecodeError:
        return {"flags": []}
