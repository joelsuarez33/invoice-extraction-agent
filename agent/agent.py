from datetime import datetime
from pathlib import Path

from schemas.invoice import ExtractedInvoice, InvoiceField
from tools.gemini_tool import extract_with_gemini
from tools.azure_di_tool import extract_with_azure_di
from config import CONFIDENCE_THRESHOLD


def _build_invoice(raw: dict, file_name: str, source: str) -> ExtractedInvoice:
    fields = raw.get("fields", {})
    mapped = {k: InvoiceField(**v) for k, v in fields.items() if isinstance(v, dict)}
    return ExtractedInvoice(
        file_name=file_name,
        source=source,
        overall_confidence=raw.get("overall_confidence", 0.0),
        received_at=datetime.now().isoformat(),
        error=raw.get("error"),
        **mapped,
    )


def run_extraction_agent(pdf_path: Path) -> ExtractedInvoice:
    name = pdf_path.name
    print(f"\n-> {name}")

    gemini_result = extract_with_gemini.invoke(str(pdf_path))
    conf = gemini_result.get("overall_confidence", 0.0)

    if not gemini_result.get("error") and conf >= CONFIDENCE_THRESHOLD:
        print(f"   Gemini  conf={conf:.2f}")
        return _build_invoice(gemini_result, name, "gemini")

    print(f"   Gemini conf={conf:.2f} below threshold -> Azure DI fallback")
    di_result = extract_with_azure_di.invoke(str(pdf_path))

    if di_result.get("error"):
        print(f"   Azure DI error: {di_result['error']}")
        return _build_invoice(gemini_result or {}, name, "gemini_low_conf")

    print(f"   Azure DI completed")
    return _build_invoice(di_result, name, "azure_di")
