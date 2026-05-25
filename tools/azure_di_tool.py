from pathlib import Path
import logging
from langchain.tools import tool
from azure.ai.documentintelligence import DocumentIntelligenceClient
from azure.core.credentials import AzureKeyCredential
from azure.core.exceptions import AzureError

from config import DI_API_KEY, DI_ENDPOINT

logger = logging.getLogger(__name__)

di_client = (
    DocumentIntelligenceClient(
        endpoint=DI_ENDPOINT,
        credential=AzureKeyCredential(DI_API_KEY),
    )
    if DI_API_KEY and DI_ENDPOINT
    else None
)

FIELD_MAP = {
    "VendorName":    "vendor",
    "VendorTaxId":   "tax_id",
    "InvoiceId":     "document_number",
    "InvoiceDate":   "document_date",
    "DueDate":       "due_date",
    "InvoiceTotal":  "total_amount",
    "PurchaseOrder": "purchase_order",
    "CurrencyCode":  "currency",
}

@tool
def extract_with_azure_di(pdf_path: str) -> dict:
    """Fallback extraction using Azure Document Intelligence for low-confidence invoices."""
    if not di_client:
        return {"overall_confidence": 0.0, "error": "Azure DI client not configured", "fields": {}}

    path = Path(pdf_path)
    if not path.exists():
        return {"overall_confidence": 0.0, "error": f"File not found: {pdf_path}", "fields": {}}

    try:
        with open(path, "rb") as f:
            poller = di_client.begin_analyze_document(
                model_id="prebuilt-invoice",
                body=f,
                content_type="application/octet-stream",
            )
            result = poller.result()
    except AzureError as ae:
        logger.error(f"Azure API Error: {str(ae)}")
        return {"overall_confidence": 0.0, "error": f"Azure failure: {str(ae)}", "fields": {}}
    except Exception as e:
        logger.error(f"Unexpected error: {str(e)}")
        return {"overall_confidence": 0.0, "error": str(e), "fields": {}}

    doc = result.documents[0] if result.get("documents") else None
    fields = {}

    # Inicializar estructura vacía basada en FIELD_MAP
    for our_key in FIELD_MAP.values():
        fields[our_key] = {"value": None, "confidence": 0.0}

    if doc and hasattr(doc, "fields") and doc.fields:
        for di_key, our_key in FIELD_MAP.items():
            field = doc.fields.get(di_key)
            if field:
                # El valor nativo está en .value (puede ser float, date, str, etc.)
                # Si no existe, recurre a .content (texto crudo detectado)
                val = getattr(field, "value", None) or getattr(field, "content", None)
                conf = getattr(field, "confidence", 0.0)
                
                fields[our_key] = {
                    "value": str(val) if val is not None else None, 
                    "confidence": float(conf)
                }

    # Inserción de valores estáticos requeridos
    fields["document_type"] = {"value": "FC", "confidence": 0.5}
    fields["delivery_note"] = {"value": None, "confidence": 0.0}

    # Calcular un promedio real de confianza de los campos extraídos (opcional, pero evita hardcodear 1.0)
    valid_confidences = [f["confidence"] for f in fields.values() if f["confidence"] > 0.0]
    overall_conf = sum(valid_confidences) / len(valid_confidences) if valid_confidences else 0.0

    return {"overall_confidence": round(overall_conf, 2), "fields": fields}