import json
import logging
from pathlib import Path
from typing import Optional

from pydantic import BaseModel, Field

from config import GEMINI_API_KEY, GEMINI_MODEL
from schemas.invoice import FIELD_NAMES, ExtractionAttempt, InvoiceField

logger = logging.getLogger(__name__)

PROMPT = (
    "Extract the fields of this Argentine supplier invoice. "
    "Return dates as YYYY-MM-DD, total_amount as a plain number with '.' as decimal separator, "
    "tax_id as the issuer's CUIT (11 digits). Use null when a field is not present; never guess."
)


class _FieldDetail(BaseModel):
    value: Optional[str] = Field(description="Extracted value as string, or null if absent.")
    confidence: float = Field(description="Confidence between 0.0 and 1.0")


class _InvoiceFields(BaseModel):
    document_type: _FieldDetail = Field(description="FC | ND | NC | REC | OT")
    vendor: _FieldDetail
    tax_id: _FieldDetail
    document_number: _FieldDetail
    delivery_note: _FieldDetail
    currency: _FieldDetail = Field(description="ARS | USD | EUR")
    total_amount: _FieldDetail
    purchase_order: _FieldDetail
    document_date: _FieldDetail
    due_date: _FieldDetail


class _Schema(BaseModel):
    overall_confidence: float
    fields: _InvoiceFields


def extract_with_gemini(pdf_path: Path) -> ExtractionAttempt:
    if not GEMINI_API_KEY:
        return ExtractionAttempt(source="gemini", error="GEMINI_API_KEY not configured")

    from google import genai
    from google.genai import types

    try:
        client = genai.Client(api_key=GEMINI_API_KEY)
        response = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=[
                types.Part.from_bytes(data=pdf_path.read_bytes(), mime_type="application/pdf"),
                PROMPT,
            ],
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=_Schema,
                temperature=0.0,
            ),
        )
        if not response.text:
            return ExtractionAttempt(source="gemini", error="empty response")
        parsed = _Schema.model_validate(json.loads(response.text))
    except Exception as e:  # SDK, network and schema errors all route to the fallback
        logger.warning("Gemini extraction failed for %s: %s", pdf_path.name, type(e).__name__)
        return ExtractionAttempt(source="gemini", error=f"{type(e).__name__}: {e}")

    fields = {
        name: InvoiceField(**getattr(parsed.fields, name).model_dump()) for name in FIELD_NAMES
    }
    return ExtractionAttempt(
        source="gemini", overall_confidence=parsed.overall_confidence, fields=fields
    )
