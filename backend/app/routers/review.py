"""Review and override endpoints — verdict overrides with audit trail."""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import LineItem, AuditLog
from app.schemas import OverrideRequest

router = APIRouter(prefix="/api/review", tags=["review"])


@router.post("/override/{line_item_id}")
def override_verdict(
    line_item_id: int,
    override: OverrideRequest,
    db: Session = Depends(get_db),
):
    """Override a line item's verdict with a reviewer comment. Creates an audit log entry."""
    li = db.query(LineItem).filter(LineItem.id == line_item_id).first()
    if not li:
        raise HTTPException(status_code=404, detail="Line item not found")

    valid_verdicts = ["compliant", "flagged", "rejected"]
    if override.verdict not in valid_verdicts:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid verdict. Must be one of: {valid_verdicts}",
        )

    # Create audit log
    audit = AuditLog(
        line_item_id=line_item_id,
        action="override",
        old_value=li.override_verdict if li.is_overridden else li.verdict,
        new_value=override.verdict,
        comment=override.comment,
        user=override.reviewer_name,
    )
    db.add(audit)

    # Apply override
    li.is_overridden = True
    li.override_verdict = override.verdict
    li.override_comment = override.comment
    li.override_by = override.reviewer_name
    li.override_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(li)

    return {
        "id": li.id,
        "verdict": li.verdict,
        "is_overridden": li.is_overridden,
        "override_verdict": li.override_verdict,
        "override_comment": li.override_comment,
        "override_by": li.override_by,
        "override_at": li.override_at.isoformat() if li.override_at else None,
    }


@router.get("/audit/{line_item_id}")
def get_audit_log(line_item_id: int, db: Session = Depends(get_db)):
    """Get the full audit trail for a line item."""
    logs = (
        db.query(AuditLog)
        .filter(AuditLog.line_item_id == line_item_id)
        .order_by(AuditLog.timestamp.desc())
        .all()
    )

    return [
        {
            "id": log.id,
            "action": log.action,
            "old_value": log.old_value,
            "new_value": log.new_value,
            "comment": log.comment,
            "user": log.user,
            "timestamp": log.timestamp.isoformat() if log.timestamp else None,
        }
        for log in logs
    ]
