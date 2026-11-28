from pathlib import Path

from agent.agent import run_extraction
from schemas.invoice import ExtractionAttempt, InvoiceField
from tests.test_validation import VALID

PDF = Path("factura_sintetica.pdf")


def attempt(source, conf=0.95, error=None, **overrides):
    values = {**VALID, **overrides}
    fields = {k: InvoiceField(value=v, confidence=conf) for k, v in values.items()}
    return ExtractionAttempt(source=source, overall_confidence=conf, fields=fields, error=error)


def never_called(_):
    raise AssertionError("fallback should not run")


def test_gemini_valid_and_confident_skips_fallback():
    r = run_extraction(PDF, lambda _: attempt("gemini"), never_called, threshold=0.8)
    assert (r.source, r.status, r.validation_errors) == ("gemini", "accepted", [])


def test_high_confidence_but_invalid_cuit_goes_to_fallback():
    r = run_extraction(
        PDF,
        lambda _: attempt("gemini", conf=0.99, tax_id="30-71234567-2"),
        lambda _: attempt("azure_di", conf=0.9),
        threshold=0.8,
    )
    assert (r.source, r.status) == ("azure_di", "accepted")


def test_low_confidence_goes_to_fallback():
    r = run_extraction(
        PDF, lambda _: attempt("gemini", conf=0.5), lambda _: attempt("azure_di", conf=0.9),
        threshold=0.8,
    )
    assert r.source == "azure_di"


def test_total_mismatch_between_extractors_needs_review():
    r = run_extraction(
        PDF,
        lambda _: attempt("gemini", conf=0.5),
        lambda _: attempt("azure_di", conf=0.9, total_amount="999.00"),
        threshold=0.8,
    )
    assert r.status == "needs_review"
    assert "mismatch:total_amount_between_extractors" in r.validation_errors


def test_both_fail():
    r = run_extraction(
        PDF,
        lambda _: ExtractionAttempt(source="gemini", error="timeout"),
        lambda _: ExtractionAttempt(source="azure_di", error="401"),
    )
    assert r.status == "failed"
    assert len(r.extractor_errors) == 2


def test_gemini_error_and_fallback_invalid_needs_review():
    r = run_extraction(
        PDF,
        lambda _: ExtractionAttempt(source="gemini", error="quota"),
        lambda _: attempt("azure_di", conf=0.9, currency=None),
        threshold=0.8,
    )
    assert (r.source, r.status) == ("azure_di", "needs_review")
    assert "missing:currency" in r.validation_errors
