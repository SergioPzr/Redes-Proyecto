"""Núcleo conversacional RAG + Function Calling del asistente del taller mecánico."""

import logging
from pathlib import Path
import re
import time

from google.genai import types
from google.genai.errors import ServerError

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
from core.tools import (
    consultar_mantenimiento,
    consultar_precios_combustible,
    enviar_correo_confirmacion,
    registrar_mantenimiento,
    reprogramar_o_actualizar_mantenimiento,
)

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

# Patrones para acelerar consultas directas de SQLite / combustible / agendamiento
_PLATE_AFTER_WORD_RE = re.compile(
    r"\bplaca\s*(?:n[uú]mero|nro\.?|#|:)?\s*"
    r"([A-Za-z0-9]{1,4}(?:-[A-Za-z0-9]{1,4}|\s+\d{3,4})?)\b",
    re.IGNORECASE,
)
_STANDALONE_PLATE_RE = re.compile(
    r"\b((?=[A-Za-z0-9]*[A-Za-z])(?=[A-Za-z0-9]*\d)[A-Za-z0-9]{2,3}[-\s]?\d{3,4})\b"
)
_ALL_VEHICLES_RE = re.compile(
    r"\b(?:qu[eé]|cu[aá]les|todos\s+los|lista(?:r)?\s+(?:de\s+)?)\s*(?:veh[ií]culos|autos|carros|placas)\b",
    re.IGNORECASE,
)
_FUEL_RE = re.compile(
    r"\b(?:combustible|gasolina|di[eé]sel|diesel|octanos|gal[oó]n)\b",
    re.IGNORECASE,
)
_BOOKING_RE = re.compile(
    r"\b(?:agendar|cita|reservar|registrar(?:\s+mantenimiento)?|programar\s+cita|"
    r"reprogramar|reagendar|posponer|cancelar(?:\s+(?:cita|mantenimiento))?|"
    r"actualizar(?:\s+(?:cita|estado|mantenimiento))?|cambiar\s+(?:fecha|hora|estado|cita)|"
    r"marcar\s+como\s+(?:completad[oa]|cancelad[oa]|en\s+proceso)|"
    r"enviar\s+correo|confirmaci[oó]n\s+por\s+correo)\b",
    re.IGNORECASE,
)

_BOOKING_TOOLS = [
    registrar_mantenimiento,
    reprogramar_o_actualizar_mantenimiento,
    enviar_correo_confirmacion,
    consultar_mantenimiento,
]
_TOOL_MAP = {fn.__name__: fn for fn in _BOOKING_TOOLS}


def _format_source_name(source: str) -> str:
    """Extrae el nombre principal de la guía sin prefijo de código ni extensión."""
    stem = Path(source).stem
    return re.sub(r"^[A-Za-z]+-[A-Za-z]+-\d+_", "", stem)


def _format_context(chunks: list[dict]) -> str:
    """Formatea los chunks recuperados con su fuente limpia y sección sin recortar texto."""
    blocks = [
        f"[Fuente: {_format_source_name(chunk['source'])} | Sección: {chunk['section']}]\n{chunk['text']}"
        for chunk in chunks
    ]
    return "\n\n---\n\n".join(blocks)


def _extract_plate(text: str) -> str | None:
    """Extrae una posible placa vehicular mencionada en la consulta."""
    m = _PLATE_AFTER_WORD_RE.search(text)
    if m:
        return m.group(1).strip()
    m2 = _STANDALONE_PLATE_RE.search(text)
    if m2:
        return m2.group(1).strip()
    return None


def _is_booking_context(pregunta: str, historial: list[dict] | None) -> bool:
    """Determina si el turno actual o el historial reciente corresponde a agendar cita o correo."""
    if _BOOKING_RE.search(pregunta):
        return True
    if "@" in pregunta or re.search(r"\b(?:km|kil[oó]metros|kilometraje)\b", pregunta, re.IGNORECASE):
        if historial:
            recent_text = " ".join(str(m.get("content", "")) for m in historial[-4:])
            if _BOOKING_RE.search(recent_text) or "kilometraje" in recent_text.lower():
                return True
    if historial:
        last_assistant = next(
            (str(m.get("content", "")) for m in reversed(historial[-2:]) if m.get("role") == "assistant"),
            "",
        )
        if any(
            kw in last_assistant.lower()
            for kw in (
                "agendar",
                "reprogramar",
                "nuevo estado",
                "nueva fecha",
                "kilometraje",
                "marca y modelo",
                "modelo del vehículo",
                "correo electrónico",
                "fecha de la cita",
                "faltan datos",
            )
        ):
            return True
    return False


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


def _execute_tool_calls(function_calls: list[types.FunctionCall]) -> types.Content:
    """Ejecuta las herramientas solicitadas por el modelo y construye el turno de respuesta."""
    response_parts: list[types.Part] = []
    for fc in function_calls:
        fn = _TOOL_MAP.get(fc.name)
        args = dict(fc.args or {})
        if fn is None:
            result = f"Herramienta desconocida: {fc.name}"
        else:
            try:
                result = str(fn(**args))
            except Exception as exc:
                logger.warning("Error ejecutando tool %s(%s): %s", fc.name, args, exc)
                result = f"Error al ejecutar {fc.name}: {exc}"

        response_parts.append(
            types.Part.from_function_response(
                name=fc.name,
                response={"result": result},
            )
        )
    return types.Content(role="user", parts=response_parts)


def _generate_with_retry(client, contents: list[types.Content], config: types.GenerateContentConfig):
    """Llama a Gemini con un reintento rápido ante 503/504 transitorio."""
    for attempt in range(2):
        try:
            return client.models.generate_content(
                model=GEMINI_MODEL,
                contents=contents,
                config=config,
            )
        except ServerError as exc:
            if attempt == 0 and getattr(exc, "code", None) in (500, 502, 503, 504):
                logger.warning("Reintentando tras error transitorio Gemini %s...", exc.code)
                time.sleep(0.5)
                continue
            raise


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

        is_booking = _is_booking_context(pregunta_limpia, historial)
        plate_candidate = None if is_booking else _extract_plate(pregunta_limpia)
        wants_all_vehicles = bool(not is_booking and _ALL_VEHICLES_RE.search(pregunta_limpia))
        wants_fuel = bool(not is_booking and _FUEL_RE.search(pregunta_limpia))

        context_blocks: list[str] = []

        # Datos en vivo desde SQLite / Combustible sin sobrecarga de tool-calling
        if wants_all_vehicles:
            context_blocks.append(
                "[Base de datos del taller — Vehículos registrados]\n"
                + consultar_mantenimiento("todos")
            )
        elif plate_candidate:
            context_blocks.append(
                f"[Base de datos del taller — Consulta placa {plate_candidate.upper()}]\n"
                + consultar_mantenimiento(plate_candidate)
            )

        if wants_fuel:
            context_blocks.append(
                "[Precios referenciales de combustible en Lima]\n"
                + consultar_precios_combustible("todos")
            )

        # Consulta ChromaDB para dudas técnicas / generales (se omite si es consulta pura de estado/combustible/cita)
        is_pure_plate_status = bool(
            plate_candidate
            and re.search(r"\b(?:estado|situaci[oó]n|historial|cita|mantenimiento|registrad)", pregunta_limpia, re.IGNORECASE)
        )
        should_query_rag = not (is_booking or wants_all_vehicles or is_pure_plate_status or wants_fuel)
        if should_query_rag:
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
                context_blocks.append(_format_context(relevantes))

        if context_blocks:
            contexto = "\n\n---\n\n".join(context_blocks)
        else:
            contexto = (
                "No se encontraron fragmentos relevantes en los manuales técnicos "
                "para esta consulta. Si aplica agendar cita o enviar correo, usa las "
                "herramientas respetando los 7 datos obligatorios (incluido modelo del vehículo y kilometraje); "
                "si no, aplica las reglas de rechazo o fallback."
            )

        prompt_turno = f"CONTEXTO:\n{contexto}\n\nPREGUNTA: {pregunta_limpia}"

        client = get_gemini_client()
        contents = _build_contents(historial, prompt_turno)

        config_kwargs: dict = {
            "system_instruction": SYSTEM_PROMPT,
            "temperature": 0.2,
            "thinking_config": types.ThinkingConfig(thinking_budget=0),
        }
        if is_booking:
            config_kwargs["tools"] = _BOOKING_TOOLS
            config_kwargs["automatic_function_calling"] = types.AutomaticFunctionCallingConfig(
                disable=True
            )

        config = types.GenerateContentConfig(**config_kwargs)

        for _ in range(4):
            response = _generate_with_retry(client, contents, config)
            function_calls = response.function_calls or []
            if not function_calls:
                texto = (response.text or "").strip()
                return texto if texto else FALLBACK_MESSAGE

            if response.candidates and response.candidates[0].content:
                contents.append(response.candidates[0].content)
            contents.append(_execute_tool_calls(function_calls))

        return FALLBACK_MESSAGE

    except Exception as exc:
        logger.exception("Error en responder(): %s", exc)
        return ERROR_MESSAGE
