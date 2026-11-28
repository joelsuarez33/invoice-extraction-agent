import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).parent
load_dotenv(BASE_DIR / ".env")

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

DI_ENDPOINT = os.getenv("DI_ENDPOINT")
# Optional: without a key, Azure DI authenticates with Entra ID (DefaultAzureCredential).
DI_API_KEY = os.getenv("DI_API_KEY")

CONFIDENCE_THRESHOLD = float(os.getenv("CONFIDENCE_THRESHOLD", "0.80"))
