from __future__ import annotations

import os

from dotenv import load_dotenv

load_dotenv()

REVERB_API_TOKEN: str = os.environ["REVERB_API_TOKEN"]
REVERB_ENV: str = os.getenv("REVERB_ENV", "production")
BASE_URL: str = "https://sandbox.reverb.com/api" if REVERB_ENV == "sandbox" else "https://api.reverb.com/api"
RATE_LIMIT_RPS: int = int(os.getenv("RATE_LIMIT_RPS", "2"))
CACHE_TTL_HOURS: int = int(os.getenv("CACHE_TTL_HOURS", "24"))
SEARCH_CACHE_TTL_MINUTES: int = int(os.getenv("SEARCH_CACHE_TTL_MINUTES", "15"))
MY_LISTINGS_CACHE_TTL_MINUTES: int = int(os.getenv("MY_LISTINGS_CACHE_TTL_MINUTES", "2"))
SEARCH_MAX_RESULTS: int = int(os.getenv("SEARCH_MAX_RESULTS", "100"))
LOG_LEVEL: str = os.getenv("LOG_LEVEL", "info")
