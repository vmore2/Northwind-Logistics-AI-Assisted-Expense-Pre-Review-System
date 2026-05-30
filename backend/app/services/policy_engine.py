"""Policy compliance engine — RAG retrieval + verdict generation."""

from __future__ import annotations

import logging
from typing import Optional

from app.schemas import (
    ReceiptExtraction,
    PolicyVerdict,
    PolicyQAResponse,
    PolicyCitation,
)
from app.services.vector_store import query_policies
from app.services.llm_client import structured_completion

logger = logging.getLogger(__name__)

# ── City tier lookup (from TEP-004 §3) ────────────────────────────────────
TIER_1_CITIES = {
    "new york", "san francisco", "boston", "washington", "los angeles",
    "seattle", "london", "zurich", "tokyo", "singapore",
    "new york city", "nyc", "sf", "dc", "la",
}
TIER_2_CITIES = {
    "chicago", "denver", "atlanta", "austin", "dallas", "houston",
    "miami", "portland", "san diego", "toronto", "amsterdam", "berlin", "sydney",
}

# ── Meal caps (from TEP-002 §2) ──────────────────────────────────────────
MEAL_CAPS = {
    "breakfast": 25.0,
    "lunch": 35.0,
    "dinner": 75.0,
    "snack": 10.0,
}
TIER_1_UPLIFT = 1.25  # TEP-002 §2.3: +25% for Tier 1 cities

# ── Lodging caps (from TEP-004 §3) ───────────────────────────────────────
LODGING_CAPS = {
    "tier_1": 350.0,
    "tier_2": 250.0,
    "tier_3": 175.0,
}


def _get_city_tier(city: str | None) -> str:
    """Determine the city tier from vendor address or trip context."""
    if not city:
        return "tier_3"
    city_lower = city.lower()
    for t1 in TIER_1_CITIES:
        if t1 in city_lower:
            return "tier_1"
    for t2 in TIER_2_CITIES:
        if t2 in city_lower:
            return "tier_2"
    return "tier_3"


def _build_context_str(
    receipt: ReceiptExtraction,
    employee_info: dict,
    trip_context: str,
) -> str:
    """Build a comprehensive context string for the LLM."""
    parts = [
        f"=== EMPLOYEE CONTEXT ===",
        f"Name: {employee_info.get('name', 'Unknown')}",
        f"Grade: {employee_info.get('grade', 'Unknown')}",
        f"Title: {employee_info.get('title', 'Unknown')}",
        f"Department: {employee_info.get('department', 'Unknown')}",
        f"Home Base: {employee_info.get('home_base', 'Unknown')}",
        f"Trip Purpose: {trip_context}",
        f"",
        f"=== RECEIPT DATA ===",
        f"Vendor: {receipt.vendor_name}",
        f"Address: {receipt.vendor_address or 'Not specified'}",
        f"Date: {receipt.date}",
        f"Type: {receipt.receipt_type}",
        f"Total: ${receipt.total:.2f}",
        f"Payment: {receipt.payment_method or 'Not specified'}",
    ]

    if receipt.receipt_type == "meal":
        parts.extend([
            f"Meal Type: {receipt.meal_type or 'Unknown'}",
            f"Contains Alcohol: {receipt.contains_alcohol}",
            f"Alcohol Total: ${receipt.alcohol_total:.2f}",
            f"Food Total: ${receipt.food_total:.2f}",
            f"Number of Guests: {receipt.number_of_guests}",
            f"External Clients Present: {receipt.has_external_clients}",
            f"Tip: ${receipt.tip or 0:.2f}",
            f"Items:",
        ])
        for item in receipt.items:
            alcohol_flag = " [ALCOHOL]" if item.is_alcohol else ""
            parts.append(f"  - {item.name}: ${item.price:.2f}{alcohol_flag}")

    elif receipt.receipt_type == "lodging":
        parts.extend([
            f"Nightly Rate: ${receipt.nightly_rate or 0:.2f}",
            f"Number of Nights: {receipt.number_of_nights or 'Unknown'}",
            f"Notes: {receipt.notes or 'None'}",
        ])

    elif receipt.receipt_type == "flight":
        parts.extend([
            f"Class: {receipt.flight_class or 'Unknown'}",
            f"Duration: {receipt.flight_duration or 'Unknown'}",
            f"Route: {receipt.flight_route or 'Unknown'}",
        ])

    elif receipt.receipt_type == "ground_transport":
        parts.extend([
            f"Service Type: {receipt.service_type or 'Unknown'}",
            f"Distance: {receipt.distance or 'Unknown'}",
        ])

    elif receipt.receipt_type == "conference_registration":
        parts.extend([
            f"Conference: {receipt.conference_name or 'Unknown'}",
            f"Includes Meals: {receipt.includes_meals}",
        ])

    if receipt.notes:
        parts.append(f"Receipt Notes: {receipt.notes}")

    return "\n".join(parts)


def generate_verdict(
    receipt: ReceiptExtraction,
    employee_info: dict,
    trip_purpose: str,
    trip_dates: str,
) -> PolicyVerdict:
    """
    Generate a policy compliance verdict for a single receipt/line item.

    1. Build a query based on expense category
    2. Retrieve relevant policy chunks
    3. Generate verdict with citations
    """
    # ── Step 1: Build retrieval query ─────────────────────────────────────
    category = receipt.receipt_type
    queries = []

    if category == "meal":
        meal_type = receipt.meal_type or "dinner"
        queries.append(f"meal expense {meal_type} cap per person reimbursable")
        if receipt.contains_alcohol:
            queries.append("alcohol policy solo travel client entertainment reimbursable")
        if receipt.tip and receipt.subtotal and receipt.tip > receipt.subtotal * 0.20:
            queries.append("tip gratuity maximum percentage reimbursable")
        # High-cost city check
        queries.append("high-cost city tier 1 meal cap increase")
    elif category == "lodging":
        queries.append("lodging hotel rate cap city tier nightly rate")
        queries.append("booking requirement concur travel tool")
    elif category == "flight":
        queries.append("air travel class of service economy premium economy business")
        queries.append("flight booking advance requirement")
    elif category == "ground_transport":
        queries.append("ground transportation rideshare uber lyft standard premium")
    elif category == "conference_registration":
        queries.append("conference attendance registration fee meals included")
    else:
        queries.append(f"expense reimbursement {category} policy")

    # Always add general receipt requirements
    queries.append("receipt requirements itemized documentation")

    # ── Step 2: Retrieve policy chunks ────────────────────────────────────
    all_chunks = []
    seen_ids = set()
    for q in queries:
        chunks = query_policies(q, n_results=5)
        for c in chunks:
            chunk_id = c["metadata"].get("chunk_id", c["text"][:50])
            if chunk_id not in seen_ids:
                seen_ids.add(chunk_id)
                all_chunks.append(c)

    # Sort by relevance (lower distance = more relevant)
    all_chunks.sort(key=lambda c: c["distance"])
    top_chunks = all_chunks[:10]

    # ── Step 3: Build policy context ──────────────────────────────────────
    policy_texts = []
    for i, chunk in enumerate(top_chunks):
        meta = chunk["metadata"]
        policy_texts.append(
            f"[Policy Chunk {i+1}] Document: {meta.get('doc_id', '?')} | "
            f"Title: {meta.get('doc_title', '?')} | "
            f"Section: {meta.get('section', '?')}\n"
            f"{chunk['text']}"
        )
    policy_context = "\n\n---\n\n".join(policy_texts)

    # ── Step 4: Generate verdict ──────────────────────────────────────────
    context_str = _build_context_str(
        receipt, employee_info,
        f"{trip_purpose} ({trip_dates})"
    )

    system_prompt = f"""You are a meticulous corporate expense policy compliance reviewer for Northwind Logistics.

Your job is to review a single expense line item against the company's Travel & Expense policies and produce a verdict.

CRITICAL RULES:
1. You MUST cite specific policy clauses with EXACT QUOTED TEXT from the policy. Do not paraphrase.
2. Verdicts must be one of: compliant, flagged, rejected, needs_review
3. Confidence must be one of: high, medium, low
4. If you cannot find a relevant policy clause, set confidence to "low" and verdict to "needs_review"
5. NEVER fabricate policy text. If unsure, say so.
6. Consider the employee's trip context (purpose, dates, companions) when evaluating.
7. For meals, check the per-person cap AND whether the city qualifies for the 25% Tier 1 uplift.
8. For alcohol, it is ONLY reimbursable during sanctioned client entertainment with external clients present AND VP approval.
9. Alcohol on solo travel is NEVER reimbursable (TEP-003 §3.1).
10. Flag items that are over cap, contain prohibited charges, or lack required documentation.
11. For lodging/hotels, the spending cap is a NIGHTLY rate cap. If the stay is for multiple nights, you MUST compare the nightly rate (room rate plus taxes and fees per night, i.e., total amount divided by the number of nights) against the nightly cap, NOT the grand total of the receipt. Do not flag lodging as over-cap if the nightly rate is within the cap.

VERDICT GUIDELINES:
- compliant: The expense clearly complies with all applicable policies.
- flagged: The expense has one or more issues that need human review (e.g., over cap, possible violation, ambiguous).
- rejected: The expense clearly violates policy with no reasonable interpretation otherwise.
- needs_review: Insufficient information or policy ambiguity — a human must decide.

=== NORTHWIND LOGISTICS POLICIES ===

{policy_context}"""

    user_prompt = f"""Review this expense for policy compliance:

{context_str}

Produce a detailed verdict with specific policy citations (exact quotes). Consider:
- Is the amount within the applicable cap?
- Are there any prohibited charges (alcohol on solo travel, personal expenses, premium services)?
- Does the receipt meet documentation requirements?
- Does the employee grade affect the approval requirements?
- Is the city a Tier 1 or Tier 2 city? Does that affect the cap?"""

    verdict = structured_completion(
        system_prompt=system_prompt,
        user_prompt=user_prompt,
        response_model=PolicyVerdict,
    )

    return verdict


def answer_policy_question(question: str) -> PolicyQAResponse:
    """
    Answer an ad-hoc question about the policy library.
    Retrieves relevant policy chunks and generates a cited answer.
    Declines questions outside the policy scope.
    """
    # Retrieve relevant chunks
    chunks = query_policies(question, n_results=8)

    policy_texts = []
    for i, chunk in enumerate(chunks):
        meta = chunk["metadata"]
        policy_texts.append(
            f"[Chunk {i+1}] Document: {meta.get('doc_id', '?')} | "
            f"Title: {meta.get('doc_title', '?')} | "
            f"Section: {meta.get('section', '?')}\n"
            f"{chunk['text']}"
        )
    policy_context = "\n\n---\n\n".join(policy_texts)

    system_prompt = f"""You are a policy assistant for Northwind Logistics. You answer questions ONLY about company policies.

CRITICAL RULES:
1. Answer ONLY based on the policy text provided below. Do NOT use external knowledge.
2. If the question is not about Northwind Logistics policies, set is_in_scope to false and politely decline.
3. If you cannot find the answer in the provided policy text, say so honestly. Do not fabricate.
4. Always cite specific policy clauses with EXACT QUOTED TEXT.
5. Set confidence based on how well the retrieved policy text answers the question.

Examples of OUT-OF-SCOPE questions (set is_in_scope=false):
- Questions about other companies' policies
- General knowledge questions
- Questions about topics not covered in Northwind's policy library
- Personal advice or opinions

=== NORTHWIND LOGISTICS POLICIES ===

{policy_context}"""

    user_prompt = f"Question: {question}"

    response = structured_completion(
        system_prompt=system_prompt,
        user_prompt=user_prompt,
        response_model=PolicyQAResponse,
    )

    return response
