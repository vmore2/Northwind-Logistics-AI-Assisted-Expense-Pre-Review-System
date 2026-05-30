"""Pydantic schemas — API request/response models AND schema-constrained LLM outputs."""

from __future__ import annotations

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


# ╔══════════════════════════════════════════════════════════════════════════════╗
# ║  LLM-Structured Output Schemas                                             ║
# ╚══════════════════════════════════════════════════════════════════════════════╝

class ExtractedItem(BaseModel):
    """A single item from a receipt."""
    name: str = Field(description="Item name as printed on receipt")
    quantity: int = Field(default=1, description="Quantity")
    price: float = Field(description="Price for this item")
    is_alcohol: bool = Field(default=False, description="Whether this item is an alcoholic beverage")


class ReceiptExtraction(BaseModel):
    """Schema-constrained output from the receipt extraction LLM call."""
    vendor_name: str = Field(description="Name of the vendor/merchant")
    vendor_address: Optional[str] = Field(default=None, description="Address of the vendor")
    date: str = Field(description="Date of the transaction (YYYY-MM-DD)")
    items: list[ExtractedItem] = Field(description="Individual items on the receipt")
    subtotal: Optional[float] = Field(default=None, description="Subtotal before tax and tip")
    tax: Optional[float] = Field(default=None, description="Tax amount")
    tip: Optional[float] = Field(default=None, description="Tip amount")
    total: float = Field(description="Grand total amount charged")
    payment_method: Optional[str] = Field(default=None, description="Payment card info (e.g. 'Visa ****6188')")
    currency: str = Field(default="USD", description="Currency code")

    # Classification fields
    receipt_type: str = Field(description="Type: meal | lodging | flight | ground_transport | conference_registration | other")
    meal_type: Optional[str] = Field(default=None, description="If meal: breakfast | lunch | dinner | snack")
    contains_alcohol: bool = Field(default=False, description="Whether any item is an alcoholic beverage")
    alcohol_total: float = Field(default=0.0, description="Total cost of alcoholic items")
    food_total: float = Field(default=0.0, description="Total cost of food items (excluding alcohol)")
    number_of_guests: int = Field(default=1, description="Number of diners/guests")
    has_external_clients: bool = Field(default=False, description="Whether external (non-Northwind) clients are present")

    # Lodging-specific
    number_of_nights: Optional[int] = Field(default=None, description="Number of nights stayed")
    nightly_rate: Optional[float] = Field(default=None, description="Per-night room rate before tax")

    # Flight-specific
    flight_class: Optional[str] = Field(default=None, description="Class of service: economy | premium_economy | business | first")
    flight_duration: Optional[str] = Field(default=None, description="Duration of flight")
    flight_route: Optional[str] = Field(default=None, description="Route like 'LAX -> DEN'")

    # Ground transport-specific
    service_type: Optional[str] = Field(default=None, description="UberX | Lyft Standard | premium | taxi | rental | etc.")
    distance: Optional[str] = Field(default=None, description="Distance traveled")

    # Conference-specific
    includes_meals: Optional[bool] = Field(default=None, description="Whether conference registration includes meals")
    conference_name: Optional[str] = Field(default=None, description="Name of the conference")

    notes: Optional[str] = Field(default=None, description="Any special notes found on the receipt")


class PolicyCitation(BaseModel):
    """A specific policy citation supporting a verdict."""
    doc_id: str = Field(description="Document ID (e.g. 'TEP-002')")
    section: str = Field(description="Section reference (e.g. '§2.3')")
    quoted_text: str = Field(description="Exact quoted text from the policy that supports this verdict")


class PolicyVerdict(BaseModel):
    """Schema-constrained output from the policy compliance LLM call."""
    category: str = Field(description="Expense category: meal_breakfast | meal_lunch | meal_dinner | lodging | flight | ground_transport | conference_registration | other")
    verdict: str = Field(description="Verdict: compliant | flagged | rejected | needs_review")
    confidence: str = Field(description="Confidence: high | medium | low")
    reasoning: str = Field(description="Detailed reasoning explaining the verdict. Must reference specific policy clauses.")
    citations: list[PolicyCitation] = Field(description="Policy citations that support the verdict. Each must include exact quoted text from the policy.")
    applicable_cap: Optional[float] = Field(default=None, description="The applicable spending cap for this expense, if any")
    amount_over_cap: Optional[float] = Field(default=None, description="How much over the cap, if applicable")
    requires_approval_from: Optional[str] = Field(default=None, description="Who needs to approve, if special approval is required")
    flags: list[str] = Field(default_factory=list, description="Specific flags: alcohol_on_solo_travel | over_meal_cap | over_lodging_cap | premium_service | missing_itemization | booked_outside_concur | etc.")


class PolicyQAResponse(BaseModel):
    """Schema-constrained output from the policy Q&A LLM call."""
    is_in_scope: bool = Field(description="Whether the question is about Northwind Logistics policies")
    answer: str = Field(description="The answer to the question, with specific policy references")
    citations: list[PolicyCitation] = Field(default_factory=list, description="Policy citations supporting the answer")
    confidence: str = Field(description="Confidence: high | medium | low")


# ╔══════════════════════════════════════════════════════════════════════════════╗
# ║  API Request/Response Schemas                                              ║
# ╚══════════════════════════════════════════════════════════════════════════════╝

class EmployeeCreate(BaseModel):
    employee_id: str
    name: str
    grade: int
    title: str
    department: str
    manager_id: Optional[str] = None
    home_base: Optional[str] = None


class EmployeeResponse(BaseModel):
    id: int
    employee_id: str
    name: str
    grade: int
    title: str
    department: str
    manager_id: Optional[str]
    home_base: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


class SubmissionCreate(BaseModel):
    employee_id: int  # DB id
    trip_purpose: str
    trip_dates: str


class SubmissionResponse(BaseModel):
    id: int
    employee_id: int
    trip_purpose: str
    trip_dates: str
    status: str
    total_amount: float
    created_at: datetime
    reviewed_at: Optional[datetime]
    employee: Optional[EmployeeResponse] = None
    line_items: list[LineItemResponse] = []

    class Config:
        from_attributes = True


class LineItemResponse(BaseModel):
    id: int
    submission_id: int
    receipt_filename: str
    original_format: str
    category: Optional[str]
    vendor: Optional[str]
    date: Optional[str]
    amount: Optional[float]
    description: Optional[str]
    extracted_data: Optional[dict]
    verdict: Optional[str]
    confidence: Optional[str]
    reasoning: Optional[str]
    policy_citations: Optional[list]
    is_overridden: bool
    override_verdict: Optional[str]
    override_comment: Optional[str]
    override_by: Optional[str]
    override_at: Optional[datetime]
    created_at: datetime

    class Config:
        from_attributes = True


class OverrideRequest(BaseModel):
    verdict: str  # compliant | flagged | rejected
    comment: str
    reviewer_name: str = "Finance Reviewer"


class PolicyQuestion(BaseModel):
    question: str


class PolicyAnswerResponse(BaseModel):
    question: str
    answer: str
    is_in_scope: bool
    citations: list[dict]
    confidence: str


class AuditLogResponse(BaseModel):
    id: int
    line_item_id: int
    action: str
    old_value: Optional[str]
    new_value: Optional[str]
    comment: Optional[str]
    user: Optional[str]
    timestamp: datetime

    class Config:
        from_attributes = True


# Fix forward reference
SubmissionResponse.model_rebuild()
