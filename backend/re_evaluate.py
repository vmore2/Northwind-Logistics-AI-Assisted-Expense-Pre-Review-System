"""Utility script to re-evaluate all line items in the database against the updated policy engine."""

from __future__ import annotations

import logging
from app.database import SessionLocal
from app.models import LineItem, Submission, Employee
from app.schemas import ReceiptExtraction
from app.services.policy_engine import generate_verdict

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def main():
    db = SessionLocal()
    try:
        line_items = db.query(LineItem).all()
        logger.info(f"Loaded {len(line_items)} line items from the database")

        for li in line_items:
            if not li.extracted_data:
                logger.warning(f"Line item {li.id} ({li.receipt_filename}) has no extracted data — skipping")
                continue

            sub = db.query(Submission).filter(Submission.id == li.submission_id).first()
            if not sub:
                logger.warning(f"Submission {li.submission_id} not found for line item {li.id} — skipping")
                continue

            emp = db.query(Employee).filter(Employee.id == sub.employee_id).first()
            if not emp:
                logger.warning(f"Employee not found for submission {sub.id} — skipping")
                continue

            employee_info = {
                "name": emp.name,
                "grade": emp.grade,
                "title": emp.title,
                "department": emp.department,
                "manager_id": emp.manager_id,
                "home_base": emp.home_base,
                "employee_id": emp.employee_id,
            }

            extraction = ReceiptExtraction(**li.extracted_data)

            logger.info(f"Re-evaluating: {li.receipt_filename} ({li.vendor})")
            verdict = generate_verdict(
                receipt=extraction,
                employee_info=employee_info,
                trip_purpose=sub.trip_purpose,
                trip_dates=sub.trip_dates,
            )

            # Update DB fields
            li.verdict = verdict.verdict
            li.confidence = verdict.confidence
            li.reasoning = verdict.reasoning
            li.policy_citations = [c.model_dump() for c in verdict.citations]
            li.category = verdict.category

            logger.info(f"-> New Verdict: {verdict.verdict} | Category: {verdict.category}")

        db.commit()
        logger.info("Database update completed successfully!")

    except Exception as e:
        logger.error(f"Error during re-evaluation: {e}", exc_info=True)
        db.rollback()
    finally:
        db.close()


if __name__ == "__main__":
    main()
