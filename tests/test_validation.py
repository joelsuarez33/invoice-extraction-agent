import pytest

from agent.validation import is_valid_cuit, parse_amount, validate

VALID = {
    "vendor": "Insumos Gamma SA",
    "tax_id": "30-71234567-1",
    "document_number": "0003-00012345",
    "total_amount": "125000.50",
    "currency": "ARS",
    "document_type": "FC",
    "document_date": "2026-10-01",
    "due_date": "2026-10-31",
}


@pytest.mark.parametrize("cuit", ["30-71234567-1", "20123456786", "30 71234567 1"])
def test_valid_cuit(cuit):
    assert is_valid_cuit(cuit)


@pytest.mark.parametrize("cuit", ["30-71234567-2", "123", None, "abc"])
def test_invalid_cuit(cuit):
    assert not is_valid_cuit(cuit)


@pytest.mark.parametrize(
    "raw, expected",
    [("1.234,56", 1234.56), ("$ 1,234.56", 1234.56), ("1234,5", 1234.5), ("1,234", 1234.0),
     (99.9, 99.9), ("", None), ("n/a", None)],
)
def test_parse_amount(raw, expected):
    assert parse_amount(raw) == expected


def test_valid_invoice_has_no_errors():
    assert validate(VALID) == []


@pytest.mark.parametrize(
    "patch, error",
    [
        ({"tax_id": "30-71234567-2"}, "invalid:tax_id_check_digit"),
        ({"total_amount": "-10"}, "invalid:total_amount_not_positive"),
        ({"total_amount": "abc"}, "invalid:total_amount_not_numeric"),
        ({"currency": "BRL"}, "invalid:currency"),
        ({"document_type": "XX"}, "invalid:document_type"),
        ({"document_date": "01/10/2026"}, "invalid:document_date_format"),
        ({"document_date": "2999-01-01", "due_date": None}, "invalid:document_date_in_future"),
        ({"due_date": "2026-09-01"}, "invalid:due_date_before_document_date"),
        ({"vendor": None}, "missing:vendor"),
    ],
)
def test_each_rule(patch, error):
    assert error in validate({**VALID, **patch})
