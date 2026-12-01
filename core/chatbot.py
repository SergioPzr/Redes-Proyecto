"""Núcleo conversacional RAG + Function Calling del asistente del taller mecánico."""

import logging
import re

from google.genai import types

from core.config import GEMINI_MODEL, HISTORY_TURNS, MAX_DIST, TOP_K
from core.embeddings import get_gemini_client
from core.prompts import (
    ERROR_MESSAGE,
    FALLBACK_MESSAGE,
    GREETING_MESSAGE,
    SYSTEM_PROMPT,
    THANKS_MESSAGE,
)
from core.retriever import buscar
from core.tools import AGENT_TOOLS

logger = logging.getLogger(__name__)

_GREETING_RE = re.compile(
    r"^(?:hola|buen(?:os|as)\s+(?:d[ií]as|tardes|noches)|buenas|hey|saludos|qu[eé]\s+tal)"
    r"(?:\s+(?:amigo|asistente|bot|taller))?[\s!?.¡¿,]*$",
    re.IGNORECASE,
)
_THANKS_RE = re.compile(
    r"^(?:muchas\s+)?gracias(?:\s+(?:por\s+todo|por\s+la\s+ayuda))?[\s!?.¡¿,]*$",
    re.IGNORECASE,
)


def _format_context(chunks: list[dict]) -> str:
    """Formatea los chunks recuperados con su fuente y sección sin recortar texto."""
    blocks = [
        f"[Fuente: {chunk['source']} | Sección: {chunk['section']}]\n{chunk['text']}"
        for chunk in chunks
    ]
    return "\n\n---\n\n".join(blocks)


def _build_contents(
    historial: list[dict] | None,
    current_prompt: str,
) -> list[types.Content]:
    """Construye la lista de contenidos para Gemini con el historial limpio recortado."""
    contents: list[types.Content] = []
    if historial:
        max_messages = HISTORY_TURNS * 2
        for msg in historial[-max_messages:]:
            if not isinstance(msg, dict):
                continue
            content_text = str(msg.get("content", "")).strip()
            if not content_text:
                continue
            role = "model" if msg.get("role") == "assistant" else "user"
            contents.append(
                types.Content(
                    role=role,
                    parts=[types.Part.from_text(text=content_text)],
                )
            )

    contents.append(
        types.Content(
            role="user",
            parts=[types.Part.from_text(text=current_prompt)],
        )
    )
    return contents


def responder(pregunta: str, historial: list[dict] | None = None) -> str:
    """
    Responde a la pregunta del usuario combinando RAG (ChromaDB) y Function Calling (SQLite/Tools).

    historial: lista de turnos previos, formato
               [{"role": "user" | "assistant", "content": "..."}]
               (solo texto limpio, sin contexto RAG).
    Devuelve: texto plano de la respuesta. Nunca lanza excepción.
    """
    try:
        if not isinstance(pregunta, str) or not pregunta.strip():
            return "Por favor, escribe tu consulta sobre el taller o tu vehículo."

        pregunta_limpia = pregunta.strip()

        if _GREETING_RE.match(pregunta_limpia):
            logger.debug("Saludo corto detectado para '%s'; sin RAG/LLM.", pregunta_limpia)
            return GREETING_MESSAGE

        if _THANKS_RE.match(pregunta_limpia):
            logger.debug("Agradecimiento corto detectado para '%s'; sin RAG/LLM.", pregunta_limpia)
            return THANKS_MESSAGE

        chunks: list[dict] = []
        try:
            chunks = buscar(pregunta_limpia, k=TOP_K)
        except Exception as rag_exc:
            logger.warning("No se pudo consultar ChromaDB: %s", rag_exc)

        distancias = [round(c["distance"], 4) for c in chunks]
        relevantes = [c for c in chunks if c["distance"] <= MAX_DIST]

        logger.debug(
            "Pregunta=%r | distancias_top_k=%s | relevantes=%d",
            pregunta_limpia,
            distancias,
            len(relevantes),
        )

        if relevantes:
            contexto = _format_context(relevantes)
        else:
            contexto = (
                "No se encontraron fragmentos relevantes en los manuales técnicos "
                "para esta consulta. Si aplica una herramienta (placa, cita, combustible "
                "o correo), ejecútala; si no, aplica las reglas de rechazo o fallback."
            )

        prompt_turno = f"CONTEXTO:\n{contexto}\n\nPREGUNTA: {pregunta_limpia}"

        client = get_gemini_client()
        contents = _build_contents(historial, prompt_turno)
        response = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=contents,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_PROMPT,
                temperature=0.2,
                tools=AGENT_TOOLS,
            ),
        )

        texto = (response.text or "").strip()
        return texto if texto else FALLBACK_MESSAGE

    except Exception as exc:
        logger.exception("Error en responder(): %s", exc)
        return ERROR_MESSAGE
