"""Seed the database with the 5 sample employees from submissions/."""

from __future__ import annotations

import json
import logging
from pathlib import Path

from sqlalchemy.orm import Session

from app.config import settings
from app.models import Employee

logger = logging.getLogger(__name__)

SAMPLE_EMPLOYEES = [
    {
        "employee_id": "NW-04821",
        "name": "Sarah Chen",
        "grade": 5,
        "title": "Operations Manager",
        "department": "Logistics Ops",
        "manager_id": "NW-03012",
        "home_base": "Irvine, CA",
    },
    {
        "employee_id": "NW-02719",
        "name": "Marcus Rivera",
        "grade": 7,
        "title": "Director, Cloud Infrastructure",
        "department": "Technology",
        "manager_id": "NW-01104",
        "home_base": "Irvine, CA",
    },
    {
        "employee_id": "NW-05117",
        "name": "Priya Patel",
        "grade": 4,
        "title": "Senior Specialist, Network Operations",
        "department": "Logistics Ops",
        "manager_id": "NW-03012",
        "home_base": "Irvine, CA",
    },
    {
        "employee_id": "NW-03488",
        "name": "James Walker",
        "grade": 6,
        "title": "Senior Manager, Carrier Relations",
        "department": "Logistics Ops",
        "manager_id": "NW-01104",
        "home_base": "Irvine, CA",
    },
    {
        "employee_id": "NW-04102",
        "name": "Linda Foster",
        "grade": 5,
        "title": "Manager, Customer Operations",
        "department": "Customer Success",
        "manager_id": "NW-02201",
        "home_base": "Irvine, CA",
    },
]


def seed_employees(db: Session) -> int:
    """
    Seed the 5 sample employees if they don't already exist.
    Returns number of employees seeded.
    """
    seeded = 0
    for emp_data in SAMPLE_EMPLOYEES:
        existing = db.query(Employee).filter(
            Employee.employee_id == emp_data["employee_id"]
        ).first()

        if existing:
            logger.debug(f"Employee {emp_data['employee_id']} already exists — skipping")
            continue

        employee = Employee(**emp_data)
        db.add(employee)
        seeded += 1
        logger.info(f"Seeded employee: {emp_data['name']} ({emp_data['employee_id']})")

    if seeded > 0:
        db.commit()
        logger.info(f"Seeded {seeded} employees")

    return seeded
