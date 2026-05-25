# Invoice Extraction Agent

Multi-model invoice extraction pipeline using LangChain tool abstraction with Gemini as primary extractor and Azure Document Intelligence as confidence-based fallback.

## Architecture
## Stack
- LangChain @tool abstraction
- Google Gemini 2.5 Flash
- Azure AI Document Intelligence (prebuilt-invoice)
- Pydantic v2 structured output
- python-dotenv config management

## Setup

`ash
pip install -r requirements.txt
`

Fill .env with your credentials (see .env variable names).

`ash
python main.py
`

## Roadmap
- [ ] SharePoint List upload via MS Graph API
- [ ] Vendor master cross-reference (DuckDB join)
- [ ] BigQuery output for GCP pipeline integration
- [ ] SAP BAPI_ACC_DOCUMENT_POST for automated accounting entry
- [ ] FastAPI wrapper for event-driven trigger
- [ ] Microsoft Fabric Notebook orchestration
