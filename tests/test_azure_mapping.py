from datetime import date
from types import SimpleNamespace as NS

from tools.azure_di_tool import map_document_fields


def test_typed_values_are_used_over_raw_content():
    doc_fields = {
        "VendorName": NS(value_string="Insumos Gamma SA", content="INSUMOS GAMMA", confidence=0.97),
        "InvoiceTotal": NS(value_currency=NS(amount=125000.5, currency_code="ARS"),
                           content="$ 125.000,50", confidence=0.93),
        "InvoiceDate": NS(value_date=date(2026, 10, 1), content="01/10/2026", confidence=0.9),
        "VendorTaxId": NS(content="30-71234567-1", confidence=0.88),
    }
    f = map_document_fields(doc_fields)
    assert f["vendor"].value == "Insumos Gamma SA"
    assert f["total_amount"].value == 125000.5
    assert f["currency"].value == "ARS"
    assert f["document_date"].value == "2026-10-01"
    assert f["tax_id"].value == "30-71234567-1"
    assert f["due_date"].value is None
