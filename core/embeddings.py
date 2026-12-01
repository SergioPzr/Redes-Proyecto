"""Cliente Gemini y generación de embeddings con reintentos ante errores 429."""

import logging
import random
import time
from google import genai
from google.genai import types
from google.genai.errors import APIError

from core.config import EMBEDDING_BATCH_SIZE, EMBEDDING_MODEL, GEMINI_API_KEY

logger = logging.getLogger(__name__)

_cached_client: genai.Client | None = None


def get_gemini_client() -> genai.Client:
    """Crea o reutiliza el cliente de google-genai usando la API key configurada."""
    global _cached_client
    if _cached_client is None:
        if not GEMINI_API_KEY:
            raise RuntimeError(
                "GEMINI_API_KEY no está configurada. Agrégala en el archivo .env."
            )
        _cached_client = genai.Client(
            api_key=GEMINI_API_KEY,
            http_options=types.HttpOptions(timeout=25000),
        )
    return _cached_client


def _is_retryable_error(exc: Exception) -> bool:
    """Determina si una excepción de Gemini corresponde a límite 429 o fallo transitorio."""
    if isinstance(exc, APIError):
        status = getattr(exc, "code", None)
        if status in (429, 500, 502, 503, 504):
            return True
    msg = str(exc).lower()
    return any(
        token in msg
        for token in ("429", "resource_exhausted", "rate limit", "quota", "temporarily", "timeout")
    )


def embed_texts(
    texts: list[str],
    client: genai.Client | None = None,
    batch_size: int = EMBEDDING_BATCH_SIZE,
    max_retries: int = 5,
    base_delay: float = 2.0,
) -> list[list[float]]:
    """Genera embeddings en lotes usando gemini-embedding-001 con backoff exponencial."""
    if not texts:
        return []

    gemini_client = client or get_gemini_client()
    all_embeddings: list[list[float]] = []

    for start in range(0, len(texts), batch_size):
        batch = texts[start : start + batch_size]
        for attempt in range(max_retries + 1):
            try:
                response = gemini_client.models.embed_content(
                    model=EMBEDDING_MODEL,
                    contents=batch,
                )
                all_embeddings.extend(list(item.values) for item in response.embeddings)
                break
            except Exception as exc:
                if attempt >= max_retries or not _is_retryable_error(exc):
                    raise
                delay = base_delay * (2**attempt) + random.uniform(0.1, 0.8)
                logger.warning(
                    "Error transitorio al generar embeddings (intento %d/%d): %s. "
                    "Reintentando en %.1fs...",
                    attempt + 1,
                    max_retries,
                    exc,
                    delay,
                )
                time.sleep(delay)

    return all_embeddings


def embed_query(text: str, client: genai.Client | None = None) -> list[float]:
    """Genera el embedding de una consulta individual sin esperas largas ante 429."""
    vectors = embed_texts([text], client=client, batch_size=1, max_retries=1, base_delay=1.0)
    return vectors[0]
