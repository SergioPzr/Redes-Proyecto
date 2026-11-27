"""Configuración centralizada del módulo RAG."""

import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

# Rutas y almacenamiento vectorial
DOCS_DIR = BASE_DIR / "docs_fuente"
INDEX_PATH = os.getenv("INDEX_PATH", str(BASE_DIR / "index" / "chroma_db"))
COLLECTION = os.getenv("CHROMA_COLLECTION", "taller")

# Parámetros de chunking (en caracteres)
CHUNK_SIZE = 600
CHUNK_OVERLAP = 100

# Parámetros de recuperación y conversación
TOP_K = 4
MAX_DIST = 0.55
HISTORY_TURNS = 4

# Modelos y credenciales Gemini
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.1-flash-lite").strip() or "gemini-3.1-flash-lite"
EMBEDDING_MODEL = os.getenv("GEMINI_EMBEDDING_MODEL", "gemini-embedding-001").strip() or "gemini-embedding-001"
EMBEDDING_BATCH_SIZE = 20

# Datos del taller
TALLER_CONTACTO = (
    os.getenv("TALLER_CONTACTO", "Tel. 999 999 999 / WhatsApp 999 999 999").strip()
    or "Tel. 999 999 999 / WhatsApp 999 999 999"
)
