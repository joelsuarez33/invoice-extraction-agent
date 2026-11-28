"""Deterministic checks. They decide acceptance; the model's self-reported confidence alone never does."""

import re
from datetime import date

DOCUMENT_TYPES = {"FC", "ND", "NC", "REC", "OT"}
CURRENCIES = {"ARS", "USD", "EUR"}
REQUIRED = ("vendor", "tax_id", "document_number", "total_amount", "document_date", "currency")

_CUIT_WEIGHTS = (5, 4, 3, 2, 7, 6, 5, 4, 3, 2)


def normalize_cuit(raw) -> str | None:
    if raw is None:
        return None
    digits = re.sub(r"\D", "", str(raw))
    return digits if len(digits) == 11 else None


def is_valid_cuit(raw) -> bool:
    digits = normalize_cuit(raw)
    if digits is None:
        return False
    total = sum(int(d) * w for d, w in zip(digits[:10], _CUIT_WEIGHTS))
    check = 11 - total % 11
    check = {11: 0, 10: 9}.get(check, check)
    return check == int(digits[10])


def parse_amount(raw) -> float | None:
    """Accepts 1234.56, '1.234,56', '$ 1,234.56', 'ARS 1234,5'."""
    if raw is None:
        return None
    if isinstance(raw, (int, float)):
        return float(raw)
    s = re.sub(r"[^\d,.\-]", "", str(raw))
    if not s:
        return None
    if "," in s and "." in s:
        if s.rfind(",") > s.rfind("."):
            s = s.replace(".", "").replace(",", ".")
        else:
            s = s.replace(",", "")
    elif "," in s:
        head, _, tail = s.rpartition(",")
        s = f"{head.replace(',', '')}.{tail}" if len(tail) != 3 else s.replace(",", "")
    try:
        return float(s)
    except ValueError:
        return None


def parse_iso_date(raw) -> date | None:
    if raw is None:
        return None
    try:
        return date.fromisoformat(str(raw)[:10])
    except ValueError:
        return None


def validate(fields: dict) -> list[str]:
    """`fields` maps field name -> value. Returns a list of human-readable errors (empty = valid)."""
    errors: list[str] = []

    for name in REQUIRED:
        if fields.get(name) in (None, ""):
            errors.append(f"missing:{name}")

    tax_id = fields.get("tax_id")
    if tax_id not in (None, "") and not is_valid_cuit(tax_id):
        errors.append("invalid:tax_id_check_digit")

    total = fields.get("total_amount")
    if total not in (None, ""):
        amount = parse_amount(total)
        if amount is None:
            errors.append("invalid:total_amount_not_numeric")
        elif amount <= 0:
            errors.append("invalid:total_amount_not_positive")

    currency = fields.get("currency")
    if currency not in (None, "") and str(currency).upper() not in CURRENCIES:
        errors.append("invalid:currency")

    doc_type = fields.get("document_type")
    if doc_type not in (None, "") and str(doc_type).upper() not in DOCUMENT_TYPES:
        errors.append("invalid:document_type")

    doc_date = parse_iso_date(fields.get("document_date"))
    if fields.get("document_date") not in (None, "") and doc_date is None:
        errors.append("invalid:document_date_format")
    if doc_date and doc_date > date.today():
        errors.append("invalid:document_date_in_future")

    due = parse_iso_date(fields.get("due_date"))
    if fields.get("due_date") not in (None, "") and due is None:
        errors.append("invalid:due_date_format")
    if doc_date and due and due < doc_date:
        errors.append("invalid:due_date_before_document_date")

    return errors
