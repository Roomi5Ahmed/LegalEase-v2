import json

from app.services.llm_client import llm_client

COST_EXTRACTOR_PROMPT = """You are a financial clause extractor. Analyze the following flagged clauses from a contract and extract any monetary penalties, fees, or financial exposures.

Rules:
1. If a clause mentions a specific dollar amount, extract it.
2. If a clause mentions a percentage or recurring fee (e.g., "monthly subscription", "annual renewal") but no total penalty, CALCULATE a logical baseline based on the document context (e.g., if monthly price is $50 and auto-renewal is 1 year, estimated exposure is $600).
3. If a clause describes a financial risk but NO value can be computed or estimated (e.g., "liable for all damages", "indeterminate fees"), set amount to null and is_variable to true.
4. Return ONLY valid JSON.

Format:
{
  "cost_items": [
    {
      "clause_ref": "string or null",
      "penalty_type": "string",
      "amount": 0.0 or null,
      "is_variable": boolean,
      "currency": "USD",
      "trigger_condition": "string",
      "worst_case_multiplier": 1.0
    }
  ]
}"""


async def extract_costs(flags: list[dict]) -> list[dict]:
    if not flags:
        return []

    clauses_text = "\n\n".join(
        f"[{f.get('clause_ref', 'Unknown')}] {f['clause_text']}" for f in flags
    )

    prompt = f"""Extract financial penalties from these flagged clauses:

{clauses_text}"""

    response_text = await llm_client.generate(
        prompt=prompt,
        system_prompt=COST_EXTRACTOR_PROMPT,
        json_mode=True,
    )

    try:
        result = json.loads(response_text)
        items = result.get("cost_items", [])
        for item in items:
            item["worst_case_total"] = item["amount"] * item.get("worst_case_multiplier", 1.0)
        return items
    except json.JSONDecodeError:
        return []
