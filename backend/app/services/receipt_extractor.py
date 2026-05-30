"""Receipt extraction — unified pipeline for PDF, image, and text receipts."""

from __future__ import annotations

import logging
from pathlib import Path

import fitz  # PyMuPDF

from app.schemas import ReceiptExtraction
from app.services.llm_client import vision_structured_completion, structured_completion

logger = logging.getLogger(__name__)

EXTRACTION_SYSTEM_PROMPT = """You are a precise receipt/invoice data extractor for a corporate expense review system.

Extract ALL information from the receipt with extreme accuracy. Pay special attention to:
1. Every line item with exact prices
2. Whether any items are alcoholic beverages (beer, wine, spirits, cocktails, hard seltzer)
3. The meal type based on time of day (breakfast <11am, lunch 11am-3pm, dinner >5pm)
4. Number of guests/diners if indicated
5. Whether external (non-company) clients are present
6. For hotels: nightly rate, number of nights, taxes/fees breakdown
7. For flights: class of service, duration, route
8. For rideshare/taxi: service level (UberX, Lyft Standard, premium, etc.)
9. For conference registrations: whether meals are included
10. Any notes on the receipt

Classify the receipt_type as one of: meal | lodging | flight | ground_transport | conference_registration | other

For meals, classify meal_type based on the time on the receipt:
- breakfast: before 11:00 AM
- lunch: 11:00 AM to 3:00 PM  
- dinner: after 5:00 PM
- snack: other times

Calculate food_total (non-alcohol food items + tax proportional to food) and alcohol_total (alcohol items + proportional tax) separately.

Be precise with amounts — use the exact amounts shown on the receipt."""


def extract_from_pdf(file_path: Path) -> ReceiptExtraction:
    """Extract receipt data from a PDF by rendering to image and using vision."""
    doc = fitz.open(str(file_path))
    page = doc[0]

    # Render at 2x resolution for clarity
    mat = fitz.Matrix(2.0, 2.0)
    pix = page.get_pixmap(matrix=mat)
    image_bytes = pix.tobytes("png")
    doc.close()

    result = vision_structured_completion(
        system_prompt=EXTRACTION_SYSTEM_PROMPT,
        user_prompt="Extract all information from this receipt/invoice image. Be precise with every amount and item.",
        image_bytes=image_bytes,
        image_mime="image/png",
        response_model=ReceiptExtraction,
    )
    return result


def extract_from_image(file_path: Path) -> ReceiptExtraction:
    """Extract receipt data from an image file (jpg/png)."""
    result = vision_structured_completion(
        system_prompt=EXTRACTION_SYSTEM_PROMPT,
        user_prompt="Extract all information from this receipt/invoice image. Be precise with every amount and item.",
        image_path=file_path,
        response_model=ReceiptExtraction,
    )
    return result


def extract_from_text(file_path: Path) -> ReceiptExtraction:
    """Extract receipt data from a plain text file."""
    text_content = file_path.read_text(encoding="utf-8", errors="replace")

    result = structured_completion(
        system_prompt=EXTRACTION_SYSTEM_PROMPT,
        user_prompt=f"Extract all information from this receipt/invoice text:\n\n{text_content}",
        response_model=ReceiptExtraction,
    )
    return result


def extract_receipt(file_path: Path) -> ReceiptExtraction:
    """
    Unified extraction entry point — dispatches based on file extension.
    """
    suffix = file_path.suffix.lower()

    if suffix == ".pdf":
        return extract_from_pdf(file_path)
    elif suffix in (".jpg", ".jpeg", ".png", ".gif", ".webp"):
        return extract_from_image(file_path)
    elif suffix in (".txt", ".text", ".csv"):
        return extract_from_text(file_path)
    else:
        logger.warning(f"Unknown format {suffix}, trying as image")
        return extract_from_image(file_path)
