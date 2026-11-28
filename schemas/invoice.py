from typing import Literal, Optional

from pydantic import BaseModel, Field

FIELD_NAMES = (
    "document_type",
    "vendor",
    "tax_id",
    "document_number",
    "delivery_note",
    "currency",
    "total_amount",
    "purchase_order",
    "document_date",
    "due_date",
)

Source = Literal["gemini", "azure_di", "none"]
Status = Literal["accepted", "needs_review", "failed"]


class InvoiceField(BaseModel):
    value: Optional[str | float] = None
    confidence: float = 0.0


class ExtractionAttempt(BaseModel):
    """Raw output of one extractor, normalized to our field names."""

    source: Source
    overall_confidence: float = 0.0
    fields: dict[str, InvoiceField] = Field(default_factory=dict)
    error: Optional[str] = None

    def value(self, name: str):
        f = self.fields.get(name)
        return f.value if f else None


class ExtractedInvoice(BaseModel):
    file_name: str
    source: Source
    status: Status
    overall_confidence: float = 0.0
    validation_errors: list[str] = Field(default_factory=list)
    extractor_errors: list[str] = Field(default_factory=list)
    document_type: InvoiceField = InvoiceField()
    vendor: InvoiceField = InvoiceField()
    tax_id: InvoiceField = InvoiceField()
    document_number: InvoiceField = InvoiceField()
    delivery_note: InvoiceField = InvoiceField()
    currency: InvoiceField = InvoiceField()
    total_amount: InvoiceField = InvoiceField()
    purchase_order: InvoiceField = InvoiceField()
    document_date: InvoiceField = InvoiceField()
    due_date: InvoiceField = InvoiceField()
    processed_at: str
