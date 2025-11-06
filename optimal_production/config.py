"""
Configuration file for Optimal Production Invoice Processor
"""

import sys
from pathlib import Path

# Add parent directory to path to import from root config
sys.path.insert(0, str(Path(__file__).parent.parent))

# Direct API key (overrides any import)
MISTRAL_API_KEY = "FCuIS8RKlI4kygZ08g6jqUlQDozUMpsx"

if not MISTRAL_API_KEY:
    try:
        from config import MISTRAL_API_KEY as IMPORTED_KEY
        MISTRAL_API_KEY = IMPORTED_KEY
    except ImportError:
        # Fallback if root config doesn't exist
        MISTRAL_API_KEY = "your-mistral-api-key-here"
        print("⚠️  Warning: Using placeholder API key. Please set MISTRAL_API_KEY in root config.py")

# Processing configuration
INVOICE_DIRECTORY = "../invoices"
OUTPUT_DIRECTORY = "results"
DEFAULT_OUTPUT_FILE = "invoice_extraction_results.json"

# Image preprocessing settings
DPI = 300  # High resolution for better OCR
CLAHE_CLIP_LIMIT = 3.0
CLAHE_TILE_SIZE = (8, 8)

# API settings
OCR_TIMEOUT = 30  # seconds
CHAT_TIMEOUT = 60  # seconds
RATE_LIMIT_DELAY = 1.5  # seconds between requests

# Cost estimates
COST_PER_OCR_CALL = 0.03  # dollars
COST_PER_CHAT_CALL = 0.02  # dollars
COST_PER_INVOICE = COST_PER_OCR_CALL + COST_PER_CHAT_CALL  # $0.05 total

