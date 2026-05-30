"""Submission lifecycle endpoints — create, list, detail, status."""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models import Submission, Employee, LineItem

router = APIRouter(prefix="/api/submissions", tags=["submissions"])


@router.post("/", status_code=201)
def create_submission(
    employee_id: int = Query(...),
    trip_purpose: str = Query(...),
    trip_dates: str = Query(...),
    db: Session = Depends(get_db),
):
    """Create a new expense submission for an employee."""
    employee = db.query(Employee).filter(Employee.id == employee_id).first()
    if not employee:
        raise HTTPException(status_code=404, detail="Employee not found")

    submission = Submission(
        employee_id=employee_id,
        trip_purpose=trip_purpose,
        trip_dates=trip_dates,
        status="pending",
    )
    db.add(submission)
    db.commit()
    db.refresh(submission)

    return {
        "id": submission.id,
        "employee_id": submission.employee_id,
        "trip_purpose": submission.trip_purpose,
        "trip_dates": submission.trip_dates,
        "status": submission.status,
        "created_at": submission.created_at.isoformat() if submission.created_at else None,
    }


@router.get("/")
def list_submissions(
    employee_id: int | None = None,
    status: str | None = None,
    sort: str = "newest",
    db: Session = Depends(get_db),
):
    """List submissions with optional filters."""
    query = db.query(Submission).options(
        joinedload(Submission.employee),
        joinedload(Submission.line_items),
    )

    if employee_id:
        query = query.filter(Submission.employee_id == employee_id)
    if status:
        query = query.filter(Submission.status == status)

    if sort == "newest":
        query = query.order_by(Submission.created_at.desc())
    else:
        query = query.order_by(Submission.created_at.asc())

    submissions = query.all()

    results = []
    for sub in submissions:
        line_items_data = []
        for li in sub.line_items:
            line_items_data.append({
                "id": li.id,
                "receipt_filename": li.receipt_filename,
                "original_format": li.original_format,
                "category": li.category,
                "vendor": li.vendor,
                "date": li.date,
                "amount": li.amount,
                "verdict": li.verdict,
                "confidence": li.confidence,
                "reasoning": li.reasoning,
                "policy_citations": li.policy_citations,
                "is_overridden": li.is_overridden,
                "override_verdict": li.override_verdict,
                "override_comment": li.override_comment,
                "override_by": li.override_by,
                "override_at": li.override_at.isoformat() if li.override_at else None,
            })

        results.append({
            "id": sub.id,
            "trip_purpose": sub.trip_purpose,
            "trip_dates": sub.trip_dates,
            "status": sub.status,
            "total_amount": sub.total_amount,
            "created_at": sub.created_at.isoformat() if sub.created_at else None,
            "reviewed_at": sub.reviewed_at.isoformat() if sub.reviewed_at else None,
            "employee": {
                "id": sub.employee.id,
                "employee_id": sub.employee.employee_id,
                "name": sub.employee.name,
                "grade": sub.employee.grade,
                "title": sub.employee.title,
                "department": sub.employee.department,
            } if sub.employee else None,
            "line_items": line_items_data,
        })

    return results


@router.get("/{submission_id}")
def get_submission(submission_id: int, db: Session = Depends(get_db)):
    """Get full submission detail with all line items."""
    sub = (
        db.query(Submission)
        .options(
            joinedload(Submission.employee),
            joinedload(Submission.line_items),
        )
        .filter(Submission.id == submission_id)
        .first()
    )
    if not sub:
        raise HTTPException(status_code=404, detail="Submission not found")

    line_items_data = []
    for li in sub.line_items:
        line_items_data.append({
            "id": li.id,
            "submission_id": li.submission_id,
            "receipt_filename": li.receipt_filename,
            "original_format": li.original_format,
            "category": li.category,
            "vendor": li.vendor,
            "date": li.date,
            "amount": li.amount,
            "description": li.description,
            "extracted_data": li.extracted_data,
            "verdict": li.verdict,
            "confidence": li.confidence,
            "reasoning": li.reasoning,
            "policy_citations": li.policy_citations,
            "is_overridden": li.is_overridden,
            "override_verdict": li.override_verdict,
            "override_comment": li.override_comment,
            "override_by": li.override_by,
            "override_at": li.override_at.isoformat() if li.override_at else None,
            "created_at": li.created_at.isoformat() if li.created_at else None,
        })

    return {
        "id": sub.id,
        "employee_id": sub.employee_id,
        "trip_purpose": sub.trip_purpose,
        "trip_dates": sub.trip_dates,
        "status": sub.status,
        "total_amount": sub.total_amount,
        "created_at": sub.created_at.isoformat() if sub.created_at else None,
        "reviewed_at": sub.reviewed_at.isoformat() if sub.reviewed_at else None,
        "employee": {
            "id": sub.employee.id,
            "employee_id": sub.employee.employee_id,
            "name": sub.employee.name,
            "grade": sub.employee.grade,
            "title": sub.employee.title,
            "department": sub.employee.department,
            "manager_id": sub.employee.manager_id,
            "home_base": sub.employee.home_base,
        } if sub.employee else None,
        "line_items": line_items_data,
    }


@router.patch("/{submission_id}/status")
def update_status(
    submission_id: int,
    status: str = Query(...),
    db: Session = Depends(get_db),
):
    """Update submission status (pending → reviewing → completed)."""
    sub = db.query(Submission).filter(Submission.id == submission_id).first()
    if not sub:
        raise HTTPException(status_code=404, detail="Submission not found")

    valid_statuses = ["pending", "reviewing", "completed"]
    if status not in valid_statuses:
        raise HTTPException(status_code=400, detail=f"Invalid status. Must be one of: {valid_statuses}")

    sub.status = status
    if status == "completed":
        sub.reviewed_at = datetime.now(timezone.utc)
    db.commit()

    return {"id": sub.id, "status": sub.status}
