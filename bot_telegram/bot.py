"""Bot de Telegram (python-telegram-bot v20+ async) reutilizable para polling y webhook."""

import asyncio
import html
import logging
import os
from pathlib import Path
import re
import time

from dotenv import load_dotenv
from telegram import Update
from telegram.constants import ChatAction, ParseMode
from telegram.error import BadRequest
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

from core.chatbot import responder
from core.config import HISTORY_TURNS

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

logger = logging.getLogger(__name__)

MAX_TELEGRAM_LEN = 3800
MAX_HISTORY_MESSAGES = HISTORY_TURNS * 2
ANTI_SPAM_SECONDS = 2.0

_historiales: dict[int, list[dict]] = {}
_ultimo_mensaje_ts: dict[int, float] = {}


def split_message(text: str, max_len: int = MAX_TELEGRAM_LEN) -> list[str]:
    """Divide un texto largo en fragmentos <= max_len preservando saltos de línea o espacios."""
    if len(text) <= max_len:
        return [text]

    parts: list[str] = []
    remaining = text
    while len(remaining) > max_len:
        split_at = remaining.rfind("\n", 0, max_len)
        if split_at <= 0:
            split_at = remaining.rfind(" ", 0, max_len)
        if split_at <= 0:
            split_at = max_len
        parts.append(remaining[:split_at].rstrip())
        remaining = remaining[split_at:].lstrip()

    if remaining:
        parts.append(remaining)
    return parts


def format_telegram_html(text: str) -> str:
    """Convierte Markdown simple (**negrita**, viñetas) a HTML seguro para Telegram."""
    escaped = html.escape(text, quote=False)
    escaped = re.sub(r"^\*\s+", "• ", escaped, flags=re.MULTILINE)
    escaped = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", escaped)
    return escaped


async def _send_response(update: Update, text: str) -> None:
    """Envía respuestas formateadas en HTML seguro con fallback automático a texto plano."""
    message = update.effective_message
    if not update.effective_chat or not message:
        return

    for chunk in split_message(text):
        safe_html = format_telegram_html(chunk)
        try:
            await message.reply_text(safe_html, parse_mode=ParseMode.HTML)
        except BadRequest as exc:
            logger.warning("Fallback a texto plano en Telegram tras error HTML: %s", exc)
            await message.reply_text(chunk)


async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Maneja el comando /start."""
    mensaje = (
        "¡Hola! Soy el **Agente Técnico de Andes Motor**.\n\n"
        "Puedo ayudarte con:\n"
        "* Consultas técnicas de mantenimiento, frenos, neumáticos, batería, tablero y CITV\n"
        "* Precios referenciales, garantías y normas del taller\n"
        "* Consultar el estado de cualquier vehículo registrado por su placa\n"
        "* Agendar, reprogramar o cancelar citas (con confirmación a tu correo)\n"
        "* Consultar precios referenciales de combustible en Lima\n\n"
        "Ejemplo: \"¿En qué estado se encuentra la placa B7X-914?\" o \"¿Cada cuánto cambio el aceite?\"\n"
        "Usa /ayuda para ver todos los comandos."
    )
    await _send_response(update, mensaje)


async def cmd_ayuda(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Maneja el comando /ayuda."""
    mensaje = (
        "**Temas y funciones disponibles en Andes Motor:**\n"
        "* Mantenimiento preventivo, frenos, llantas, batería y testigos del tablero\n"
        "* Consulta de historial y estado por placa (ej. B7X-914)\n"
        "* Agendamiento, reprogramación y cancelación de citas por correo\n"
        "* Precios de combustible en Lima y tarifario de servicios\n\n"
        "**Comandos disponibles:**\n"
        "/start - Mensaje de bienvenida y ejemplos\n"
        "/ayuda - Ver esta lista de funciones y comandos\n"
        "/reiniciar - Borrar el historial de nuestra conversación"
    )
    await _send_response(update, mensaje)


async def cmd_reiniciar(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Maneja el comando /reiniciar borrando el historial del chat actual."""
    if update.effective_chat:
        _historiales.pop(update.effective_chat.id, None)
    await _send_response(
        update,
        "Historial reiniciado. Puedes hacerme una nueva consulta cuando quieras.",
    )


async def _keep_typing(bot, chat_id: int, stop_event: asyncio.Event) -> None:
    """Mantiene el estado 'escribiendo...' activo en Telegram mientras se procesa la respuesta."""
    while not stop_event.is_set():
        try:
            await bot.send_chat_action(chat_id=chat_id, action=ChatAction.TYPING)
        except Exception:
            pass
        try:
            await asyncio.wait_for(stop_event.wait(), timeout=4.0)
        except asyncio.TimeoutError:
            pass


async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Procesa mensajes de texto enviando la consulta al núcleo RAG + Tools."""
    message = update.effective_message
    if not message or not update.effective_chat:
        return

    chat_id = update.effective_chat.id
    texto = (message.text or "").strip()
    if not texto:
        return

    now = time.monotonic()
    last_ts = _ultimo_mensaje_ts.get(chat_id, 0.0)
    if now - last_ts < ANTI_SPAM_SECONDS:
        await _send_response(
            update,
            "Por favor espera un par de segundos antes de enviar otro mensaje.",
        )
        return
    _ultimo_mensaje_ts[chat_id] = now

    stop_typing = asyncio.Event()
    typing_task = asyncio.create_task(_keep_typing(context.bot, chat_id, stop_typing))

    try:
        historial = list(_historiales.get(chat_id, []))
        respuesta = await asyncio.to_thread(responder, texto, historial)

        nuevo_historial = historial + [
            {"role": "user", "content": texto},
            {"role": "assistant", "content": respuesta},
        ]
        _historiales[chat_id] = nuevo_historial[-MAX_HISTORY_MESSAGES:]

        await _send_response(update, respuesta)
    except Exception as exc:
        logger.exception("Error procesando mensaje en chat %s: %s", chat_id, exc)
        await _send_response(
            update,
            "Ocurrió un error inesperado al atender tu consulta. Por favor intenta de nuevo.",
        )
    finally:
        stop_typing.set()
        await typing_task


async def handle_non_text(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Responde con un aviso breve ante mensajes que no son texto."""
    if not update.effective_message:
        return
    await _send_response(
        update,
        "Por ahora solo entiendo texto. Por favor, escríbeme tu consulta sobre el taller.",
    )


async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Loguea errores globales de Telegram sin detener el bot."""
    logger.exception("Excepción no controlada en Telegram: %s", context.error)


def create_application(token: str | None = None, for_webhook: bool = False) -> Application:
    """Construye la instancia de Application con todos los handlers del bot."""
    resolved_token = (token or os.getenv("TELEGRAM_BOT_TOKEN", "")).strip()
    if not resolved_token:
        raise RuntimeError(
            "TELEGRAM_BOT_TOKEN no está configurado. Agrégalo en tu archivo .env."
        )

    builder = Application.builder().token(resolved_token)
    if for_webhook:
        builder = builder.updater(None)

    app = builder.build()
    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("ayuda", cmd_ayuda))
    app.add_handler(CommandHandler("reiniciar", cmd_reiniciar))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))
    app.add_handler(MessageHandler(~filters.TEXT & ~filters.COMMAND, handle_non_text))
    app.add_error_handler(error_handler)
    return app


def main() -> None:
    """Inicializa y ejecuta el bot de Telegram en modo polling independiente."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )
    app = create_application(for_webhook=False)
    logger.info("Bot de Telegram iniciado en modo polling...")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
