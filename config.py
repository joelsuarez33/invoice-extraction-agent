from pathlib import Path
from dotenv import load_dotenv
import os

BASE_DIR = Path(__file__).parent
load_dotenv(BASE_DIR / ".env")

GE_API_KEY            = os.getenv("GE_API_KEY")
DI_API_KEY            = os.getenv("DI_API_KEY")
DI_ENDPOINT           = os.getenv("DI_ENDPOINT")
CONFIDENCE_THRESHOLD  = float(os.getenv("CONFIDENCE_THRESHOLD", 0.80))
INVOICES_DIR          = BASE_DIR
