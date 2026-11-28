import logging
from pathlib import Path

from config import DI_API_KEY, DI_ENDPOINT
from schemas.invoice import FIELD_NAMES, ExtractionAttempt, InvoiceField

logger = logging.getLogger(__name__)

# prebuilt-invoice field -> our field. Currency is not its own field: it comes from InvoiceTotal.
FIELD_MAP = {
    "VendorName": "vendor",
    "VendorTaxId": "tax_id",
    "InvoiceId": "document_number",
    "InvoiceDate": "document_date",
    "DueDate": "due_date",
    "InvoiceTotal": "total_amount",
    "PurchaseOrder": "purchase_order",
}


def _client():
    from azure.ai.documentintelligence import DocumentIntelligenceClient

    if DI_API_KEY:
        from azure.core.credentials import AzureKeyCredential

        credential = AzureKeyCredential(DI_API_KEY)
    else:
        from azure.identity import DefaultAzureCredential

        credential = DefaultAzureCredential()
    return DocumentIntelligenceClient(endpoint=DI_ENDPOINT, credential=credential)


def map_document_fields(doc_fields: dict) -> dict[str, InvoiceField]:
    """Map Azure DI DocumentField objects to our fields, using typed values over raw content."""
    fields = {name: InvoiceField() for name in FIELD_NAMES}
    for di_key, ours in FIELD_MAP.items():
        f = (doc_fields or {}).get(di_key)
        if f is None:
            continue
        conf = float(getattr(f, "confidence", None) or 0.0)
        currency = getattr(f, "value_currency", None)
        if currency is not None:
            fields[ours] = InvoiceField(value=float(currency.amount), confidence=conf)
            code = getattr(currency, "currency_code", None)
            if code:
                fields["currency"] = InvoiceField(value=code, confidence=conf)
            continue
        d = getattr(f, "value_date", None)
        if d is not None:
            fields[ours] = InvoiceField(value=d.isoformat(), confidence=conf)
            continue
        val = getattr(f, "value_string", None) or getattr(f, "content", None)
        fields[ours] = InvoiceField(value=val, confidence=conf)
    return fields


def extract_with_azure_di(pdf_path: Path) -> ExtractionAttempt:
    if not DI_ENDPOINT:
        return ExtractionAttempt(source="azure_di", error="DI_ENDPOINT not configured")
    try:
        with open(pdf_path, "rb") as fh:
            poller = _client().begin_analyze_document(
                "prebuilt-invoice", body=fh, content_type="application/octet-stream"
            )
        result = poller.result()
    except Exception as e:
        logger.warning("Azure DI failed for %s: %s", pdf_path.name, type(e).__name__)
        return ExtractionAttempt(source="azure_di", error=f"{type(e).__name__}: {e}")

    if not result.documents:
        return ExtractionAttempt(source="azure_di", error="no invoice detected")

    doc = result.documents[0]
    fields = map_document_fields(doc.fields)
    scores = [f.confidence for f in fields.values() if f.value is not None]
    overall = round(sum(scores) / len(scores), 2) if scores else 0.0
    return ExtractionAttempt(source="azure_di", overall_confidence=overall, fields=fields)
