"""Receipt upload, extraction, and verdict generation endpoints."""

from __future__ import annotations

import logging
import shutil
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models import Submission, LineItem, Employee
from app.services.receipt_extractor import extract_receipt
from app.services.policy_engine import generate_verdict

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/receipts", tags=["receipts"])


@router.post("/upload/{submission_id}")
async def upload_receipts(
    submission_id: int,
    files: list[UploadFile] = File(...),
    db: Session = Depends(get_db),
):
    """
    Upload one or more receipts to a submission.
    Each receipt is saved, extracted, and gets a policy verdict.
    """
    submission = db.query(Submission).filter(Submission.id == submission_id).first()
    if not submission:
        raise HTTPException(status_code=404, detail="Submission not found")

    employee = db.query(Employee).filter(Employee.id == submission.employee_id).first()
    if not employee:
        raise HTTPException(status_code=404, detail="Employee not found")

    # Prepare employee info dict for the policy engine
    employee_info = {
        "name": employee.name,
        "grade": employee.grade,
        "title": employee.title,
        "department": employee.department,
        "manager_id": employee.manager_id,
        "home_base": employee.home_base,
        "employee_id": employee.employee_id,
    }

    results = []

    for file in files:
        try:
            # ── 1. Save file ─────────────────────────────────────────────
            upload_dir = settings.upload_dir / str(submission_id)
            upload_dir.mkdir(parents=True, exist_ok=True)

            file_path = upload_dir / file.filename
            with open(file_path, "wb") as f:
                content = await file.read()
                f.write(content)

            suffix = file_path.suffix.lower().lstrip(".")
            original_format = suffix if suffix in ("pdf", "jpg", "jpeg", "png", "gif", "txt", "text") else "unknown"

            # ── 2. Extract receipt data ──────────────────────────────────
            logger.info(f"Extracting receipt: {file.filename}")
            extraction = extract_receipt(file_path)

            # ── 3. Generate policy verdict ───────────────────────────────
            logger.info(f"Generating verdict for: {file.filename}")
            verdict = generate_verdict(
                receipt=extraction,
                employee_info=employee_info,
                trip_purpose=submission.trip_purpose,
                trip_dates=submission.trip_dates,
            )

            # ── 4. Create line item ──────────────────────────────────────
            line_item = LineItem(
                submission_id=submission_id,
                receipt_filename=file.filename,
                original_format=original_format,
                category=verdict.category,
                vendor=extraction.vendor_name,
                date=extraction.date,
                amount=extraction.total,
                description=f"{extraction.vendor_name} - {extraction.receipt_type}",
                extracted_data=extraction.model_dump(),
                verdict=verdict.verdict,
                confidence=verdict.confidence,
                reasoning=verdict.reasoning,
                policy_citations=[c.model_dump() for c in verdict.citations],
            )
            db.add(line_item)
            db.commit()
            db.refresh(line_item)

            results.append({
                "id": line_item.id,
                "receipt_filename": file.filename,
                "status": "processed",
                "vendor": extraction.vendor_name,
                "amount": extraction.total,
                "category": verdict.category,
                "verdict": verdict.verdict,
                "confidence": verdict.confidence,
            })

        except Exception as e:
            logger.error(f"Error processing {file.filename}: {e}", exc_info=True)
            # Still create a line item but mark as needs_review
            line_item = LineItem(
                submission_id=submission_id,
                receipt_filename=file.filename,
                original_format=suffix if 'suffix' in dir() else "unknown",
                verdict="needs_review",
                confidence="low",
                reasoning=f"Error during processing: {str(e)}",
            )
            db.add(line_item)
            db.commit()

            results.append({
                "receipt_filename": file.filename,
                "status": "error",
                "error": str(e),
            })

    # Update submission total
    total = sum(
        li.amount or 0
        for li in db.query(LineItem).filter(LineItem.submission_id == submission_id).all()
    )
    submission.total_amount = total
    submission.status = "reviewing"
    db.commit()

    return {"submission_id": submission_id, "processed": len(results), "results": results}


@router.get("/{line_item_id}")
def get_line_item(line_item_id: int, db: Session = Depends(get_db)):
    """Get detailed info for a single line item."""
    li = db.query(LineItem).filter(LineItem.id == line_item_id).first()
    if not li:
        raise HTTPException(status_code=404, detail="Line item not found")

    return {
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
    }
