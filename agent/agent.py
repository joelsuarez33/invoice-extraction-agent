"""Routing: Gemini first, Azure DI as fallback, deterministic validation as the gate."""

from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

from agent.validation import parse_amount, validate
from config import CONFIDENCE_THRESHOLD
from schemas.invoice import ExtractedInvoice, ExtractionAttempt

Extractor = Callable[[Path], ExtractionAttempt]


def _values(attempt: ExtractionAttempt) -> dict:
    return {name: f.value for name, f in attempt.fields.items()}


def _passes(attempt: ExtractionAttempt, errors: list[str], threshold: float) -> bool:
    return attempt.error is None and not errors and attempt.overall_confidence >= threshold


def _to_invoice(file_name: str, attempt: ExtractionAttempt, status: str,
                errors: list[str], extractor_errors: list[str]) -> ExtractedInvoice:
    return ExtractedInvoice(
        file_name=file_name,
        source=attempt.source,
        status=status,
        overall_confidence=attempt.overall_confidence,
        validation_errors=errors,
        extractor_errors=extractor_errors,
        processed_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
        **attempt.fields,
    )


def run_extraction(
    pdf_path: Path,
    primary: Extractor,
    fallback: Extractor,
    threshold: float = CONFIDENCE_THRESHOLD,
) -> ExtractedInvoice:
    name = pdf_path.name
    extractor_errors: list[str] = []

    first = primary(pdf_path)
    first_errors = validate(_values(first)) if first.error is None else []
    if first.error:
        extractor_errors.append(f"{first.source}: {first.error}")
    if _passes(first, first_errors, threshold):
        return _to_invoice(name, first, "accepted", [], extractor_errors)

    second = fallback(pdf_path)
    second_errors = validate(_values(second)) if second.error is None else []
    if second.error:
        extractor_errors.append(f"{second.source}: {second.error}")

    candidates = [
        (a, e) for a, e in ((first, first_errors), (second, second_errors)) if a.error is None
    ]
    if not candidates:
        return _to_invoice(name, ExtractionAttempt(source="none"), "failed",
                           ["no_extractor_succeeded"], extractor_errors)

    best, best_errors = min(candidates, key=lambda c: (len(c[1]), -c[0].overall_confidence))
    best_errors = list(best_errors)

    # Both extractors ran: a disagreement on the total is a review signal even if each looks valid.
    if len(candidates) == 2:
        t1, t2 = parse_amount(first.value("total_amount")), parse_amount(second.value("total_amount"))
        if t1 is not None and t2 is not None and abs(t1 - t2) > 0.01:
            best_errors.append("mismatch:total_amount_between_extractors")

    status = "accepted" if _passes(best, best_errors, threshold) else "needs_review"
    return _to_invoice(name, best, status, best_errors, extractor_errors)
