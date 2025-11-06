"""
Configuration for single-model OCR processor
"""

import sys
from pathlib import Path

# Add parent directory to path to import config
parent_dir = Path(__file__).parent.parent
sys.path.append(str(parent_dir))

# Direct API key (overrides any import)
MISTRAL_API_KEY = "FCuIS8RKlI4kygZ08g6jqUlQDozUMpsx"

if not MISTRAL_API_KEY:
    try:
        from config import MISTRAL_API_KEY as IMPORTED_KEY
        MISTRAL_API_KEY = IMPORTED_KEY
    except ImportError:
        print("⚠️  Please set MISTRAL_API_KEY")
        MISTRAL_API_KEY = None

