"""Configuración centralizada del módulo RAG, base de datos SQLite y SMTP."""

import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

# Rutas y almacenamiento vectorial / relacional
DOCS_DIR = BASE_DIR / "docs_fuente"
INDEX_PATH = os.getenv("INDEX_PATH", str(BASE_DIR / "index" / "chroma_db"))
COLLECTION = os.getenv("CHROMA_COLLECTION", "taller")
DB_PATH = Path(os.getenv("DB_PATH", str(BASE_DIR / "data" / "taller.db")))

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

# Configuración SMTP / Email HTTPS opcional para envío de correos de confirmación
EMAIL_WEBHOOK_URL = os.getenv("EMAIL_WEBHOOK_URL", "").strip()
BREVO_API_KEY = os.getenv("BREVO_API_KEY", "").strip()
RESEND_API_KEY = os.getenv("RESEND_API_KEY", "").strip()
SMTP_HOST = os.getenv("SMTP_HOST", "").strip()
SMTP_PORT = int(os.getenv("SMTP_PORT", "587").strip() or "587")
SMTP_USER = os.getenv("SMTP_USER", "").strip()
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "").strip()
if SMTP_HOST.lower() == "smtp.gmail.com":
    SMTP_PASSWORD = SMTP_PASSWORD.replace(" ", "")

# Datos del taller
TALLER_CONTACTO = (
    os.getenv("TALLER_CONTACTO", "Tel. 999 999 999 / WhatsApp 999 999 999").strip()
    or "Tel. 999 999 999 / WhatsApp 999 999 999"
)
