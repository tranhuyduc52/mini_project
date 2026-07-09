import os
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("API_KEY")

if not API_KEY:
    raise RuntimeError("API_KEY is required.")

ARTICLE_LIMIT_RAW = os.getenv("ARTICLE_LIMIT")
ARTICLE_LIMIT = int(ARTICLE_LIMIT_RAW) if ARTICLE_LIMIT_RAW else None