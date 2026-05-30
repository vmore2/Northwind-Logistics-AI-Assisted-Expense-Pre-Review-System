"""Policy Q&A endpoint — ad-hoc questions with cited, grounded answers."""

from fastapi import APIRouter

from app.schemas import PolicyQuestion, PolicyAnswerResponse
from app.services.policy_engine import answer_policy_question

router = APIRouter(prefix="/api/policy", tags=["policy"])


@router.post("/ask", response_model=PolicyAnswerResponse)
def ask_policy_question(question: PolicyQuestion):
    """
    Ask an ad-hoc question about Northwind Logistics policies.
    Returns a cited, grounded answer — or declines if the question is out of scope.
    """
    response = answer_policy_question(question.question)

    return PolicyAnswerResponse(
        question=question.question,
        answer=response.answer,
        is_in_scope=response.is_in_scope,
        citations=[c.model_dump() for c in response.citations],
        confidence=response.confidence,
    )
