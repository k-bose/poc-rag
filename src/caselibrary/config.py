import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[2] / ".env")


def _env(name, default):
    value = os.environ.get(name)
    return value if value not in (None, "") else default


LLM_BASE_URL = _env("LLM_BASE_URL", "http://localhost:8083/v1")
LLM_API_KEY = _env("LLM_API_KEY", "llama")
LLM_MODEL = _env("LLM_MODEL", "Qwen4-35B-A3B")
EMBED_MODEL = _env("EMBED_MODEL", "sentence-transformers/embeddinggemma-300m-medical")
OPENI_DATA_DIR = _env("OPENI_DATA_DIR", "/mnt/hdd-r0/plaksha-confai26/data/open-i")
LANCEDB_DIR = _env("LANCEDB_DIR", "data/lancedb")
RETRIEVAL_K = int(_env("RETRIEVAL_K", "3"))
RETRIEVAL_MIN_SCORE = float(_env("RETRIEVAL_MIN_SCORE", "0.30"))
GEN_TEMPERATURE = float(_env("GEN_TEMPERATURE", "0.1"))
GEN_MAX_TOKENS = int(_env("GEN_MAX_TOKENS", "512"))
