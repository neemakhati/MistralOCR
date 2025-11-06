import os
from dotenv import load_dotenv

load_dotenv()

# Direct API key (overrides .env if present)
MISTRAL_API_KEY = "FCuIS8RKlI4kygZ08g6jqUlQDozUMpsx"

# Fallback to environment variable if direct key is not set
if not MISTRAL_API_KEY:
    MISTRAL_API_KEY = os.getenv("MISTRAL_API_KEY")
    if not MISTRAL_API_KEY:
        raise ValueError("MISTRAL_API_KEY not found")

