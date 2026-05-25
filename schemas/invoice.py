from pydantic import BaseModel
from typing import Optional


class InvoiceField(BaseModel):
    value: Optional[str | float] = None
    confidence: float = 0.0


class ExtractedInvoice(BaseModel):
    file_name: str
    source: str  # gemini | azure_di | gemini_low_conf
    overall_confidence: float = 0.0
    document_type:   InvoiceField = InvoiceField()
    vendor:          InvoiceField = InvoiceField()
    tax_id:          InvoiceField = InvoiceField()
    document_number: InvoiceField = InvoiceField()
    delivery_note:   InvoiceField = InvoiceField()
    currency:        InvoiceField = InvoiceField()
    total_amount:    InvoiceField = InvoiceField()
    purchase_order:  InvoiceField = InvoiceField()
    document_date:   InvoiceField = InvoiceField()
    due_date:        InvoiceField = InvoiceField()
    received_at:     Optional[str] = None
    error:           Optional[str] = None
