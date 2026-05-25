import logging
from pathlib import Path
from pydantic import BaseModel, Field
from typing import Optional, Literal
from langchain.tools import tool
from google import genai
from google.genai import types
from google.genai.errors import APIError

from config import GE_API_KEY

logger = logging.getLogger(__name__)

# Definición del esquema estricto usando Pydantic
class FieldDetail(BaseModel):
    value: Optional[str] = Field(description="The extracted value formatted as string. Use YYYY-MM-DD for dates.")
    confidence: float = Field(description="Confidence score between 0.0 and 1.0")

class InvoiceFields(BaseModel):
    document_type: FieldDetail = Field(description="Values: FC | ND | NC | REC | OT")
    vendor: FieldDetail
    tax_id: FieldDetail
    document_number: FieldDetail
    delivery_note: FieldDetail
    currency: FieldDetail = Field(description="Values: ARS | USD | EUR")
    total_amount: FieldDetail
    purchase_order: FieldDetail
    document_date: FieldDetail
    due_date: FieldDetail

class InvoiceExtractionSchema(BaseModel):
    overall_confidence: float
    fields: InvoiceFields

@tool
def extract_with_gemini(pdf_path: str) -> dict:
    """Extracts invoice fields from an Argentine PDF invoice using Gemini structured outputs."""
    if not GE_API_KEY:
        return {"overall_confidence": 0.0, "error": "Gemini API key not configured", "fields": {}}

    path = Path(pdf_path)
    if not path.exists():
        return {"overall_confidence": 0.0, "error": f"File not found: {pdf_path}", "fields": {}}

    try:
        # Inicialización perezosa (lazy) dentro de la función para evitar crasheos al importar
        client = genai.Client(api_key=GE_API_KEY)
        
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=[
                types.Part.from_bytes(data=path.read_bytes(), mime_type="application/pdf"),
                "Analyze this Argentine invoice PDF and extract the required fields accurately matching the schema.",
            ],
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=InvoiceExtractionSchema,
                temperature=0.1, # Minimiza variabilidad
            ),
        )

        raw_text = response.text
        if not raw_text:
            return {"overall_confidence": 0.0, "error": "Empty response from Gemini API", "fields": {}}

        # La respuesta ya es un string JSON válido que mapea directamente al esquema estructurado
        import json
        result = json.loads(raw_text)

        if result.get("overall_confidence", 0.0) < 0.80:
            logger.warning(f"[Gemini low conf] Confidence below threshold for file: {path.name}")

        return result

    except APIError as ae:
        logger.error(f"Gemini API Error: {str(ae)}")
        return {"overall_confidence": 0.0, "error": f"Gemini API failure: {str(ae)}", "fields": {}}
    except Exception as e:
        logger.error(f"Unexpected error in Gemini extraction: {str(e)}")
        return {"overall_confidence": 0.0, "error": str(e), "fields": {}}