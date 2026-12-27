import os
from pathlib import Path

try:
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).resolve().parent / ".env")
except ImportError:
    pass

# Paths
BASE_DIR = Path(__file__).resolve().parent
QDRANT_STORAGE_PATH = str(BASE_DIR / "qdrant_db")
FEEDS_FILE = str(BASE_DIR / "feeds.json")
SQLITE_DB_PATH = str(BASE_DIR / "articles.db")

# Qdrant Collection Settings
COLLECTION_NAME = "news_articles"
DENSE_MODEL_NAME = "BAAI/bge-small-en-v1.5"
SPARSE_MODEL_NAME = "Qdrant/bm25"

# LLM Settings (Free tier on Google AI Studio)
DEFAULT_GEMINI_MODEL = "gemini-3.8-flash"
GEMINI_MODELS = [
    "gemini-3.8-flash",
    "gemini-3.6-flash",
    "gemini-3.5-flash-lite",
]

# Ingestion Settings
MAX_ARTICLES_PER_FEED = 18
MAX_CHUNKS_PER_ARTICLE_RETRIEVAL = 2
LIVE_SEARCH_MAX_RESULTS = 10

# Network safety: hard timeouts (seconds) and parallel article downloads
FEED_TIMEOUT_S = 20
SCRAPE_TIMEOUT_S = 15
SCRAPE_WORKERS = 6

# Polite scraping: obey robots.txt and wait this many seconds between requests to the same site
RESPECT_ROBOTS = True
SCRAPE_DOMAIN_DELAY_S = 0.5

# Live-search articles are kept this many days, then removed at the next ingestion run
LIVE_RETENTION_DAYS = 7

# The "Refresh All Feeds" button is shown only when ADMIN_MODE=1 (set it in your .env for local use)
ADMIN_MODE = os.environ.get("ADMIN_MODE", "").strip() == "1"
CHUNK_SIZE = 500
CHUNK_OVERLAP = 50
SIMILARITY_DEDUP_THRESHOLD = 0.88
