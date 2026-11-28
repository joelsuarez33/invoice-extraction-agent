# Invoice Extraction Agent

[![CI](https://github.com/joelsuarez33/invoice-extraction-agent/actions/workflows/ci.yml/badge.svg)](https://github.com/joelsuarez33/invoice-extraction-agent/actions/workflows/ci.yml)

Turns Argentine supplier invoices (PDF) into validated, structured records ready for an AP team to load.
Gemini extracts the fields; Azure Document Intelligence is the fallback; **deterministic rules decide what is accepted**.

## The problem

AP teams retype vendor, CUIT, invoice number, dates and total from every PDF.
An LLM can read the PDF, but it also reports its own confidence, and a model that is
confidently wrong about a CUIT or a total is worse than no automation at all.

So the model never decides on its own whether an extraction is good. Rules do.

## How it works

```mermaid
flowchart LR
    A[PDF invoice] --> B[Gemini<br/>structured output]
    B --> C{Rules pass<br/>and confidence ≥ threshold?}
    C -- yes --> OK[accepted]
    C -- no --> D[Azure DI<br/>prebuilt-invoice]
    D --> E[Pick the attempt with<br/>fewest rule violations]
    E --> F{Totals agree<br/>and rules pass?}
    F -- yes --> OK
    F -- no --> R[needs_review]
```

| Step | Deterministic or LLM | Why |
|---|---|---|
| Field extraction | LLM (Gemini) | Layouts vary per supplier; templates do not scale |
| Fallback extraction | Azure DI `prebuilt-invoice` | A second, independent model to cross-check |
| CUIT check digit, amount parsing, dates, currency and document type | Rules (`agent/validation.py`) | These have one right answer; no model needed |
| Accept / review | Rules | Model confidence alone is not evidence |
| Total mismatch between extractors | Rules | Two models disagreeing is the strongest review signal |

Each output record carries `status` (`accepted`, `needs_review`, `failed`), the `source` used,
per-field confidence and the list of `validation_errors`, so a reviewer sees *why* an invoice was flagged.

### Rules applied

- Required fields: vendor, CUIT, invoice number, total, date, currency.
- CUIT: 11 digits with a valid mod-11 check digit.
- Total: numeric (handles `1.234,56`, `$ 1,234.56`) and positive.
- Dates: ISO format, not in the future, due date not before invoice date.
- Currency in `ARS | USD | EUR`; document type in `FC | ND | NC | REC | OT`.

## Quick start

```bash
git clone https://github.com/joelsuarez33/invoice-extraction-agent.git
cd invoice-extraction-agent
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
cp .env.example .env   # fill in your own values; .env is gitignored
python main.py path/to/invoices --out output/extraction_results.json
```

Azure DI authenticates with `DI_API_KEY` if set, otherwise with Entra ID
(`DefaultAzureCredential`, e.g. after `az login`).

Example output record:

```json
{
  "file_name": "factura_0003-00012345.pdf",
  "source": "gemini",
  "status": "accepted",
  "overall_confidence": 0.95,
  "validation_errors": [],
  "vendor": {"value": "Insumos Gamma SA", "confidence": 0.97},
  "tax_id": {"value": "30-71234567-1", "confidence": 0.96},
  "total_amount": {"value": "125000.50", "confidence": 0.94}
}
```

(Synthetic values. No real supplier data is included in this repository.)

## Tests

```bash
pytest -q
```

The suite runs without credentials: extractors are injected, so routing, validation and the
Azure DI field mapping are tested with synthetic data. CI runs the tests and a gitleaks secret scan on every push.

## Project layout

```
agent/validation.py    deterministic rules
agent/agent.py         routing between extractors
tools/gemini_tool.py   Gemini structured-output extractor
tools/azure_di_tool.py Azure DI extractor and field mapping
schemas/invoice.py     Pydantic models for attempts and final records
main.py                CLI
```

## Next steps

- Match the extracted CUIT against the vendor master and the PO against open purchase orders.
- Write accepted records to the AP staging table; route `needs_review` to a review queue.
