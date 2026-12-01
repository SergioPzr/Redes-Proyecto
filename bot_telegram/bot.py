"""Bot de Telegram (python-telegram-bot v20+ async) para el asistente del taller."""

import asyncio
import logging
import os
import time
from pathlib import Path

from dotenv import load_dotenv
from telegram import Update
from telegram.constants import ChatAction
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

from core.chatbot import responder

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

MAX_TELEGRAM_LEN = 4096
MAX_HISTORY_MESSAGES = 8  # últimos 4 turnos (user + assistant)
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


async def _send_plain_text(update: Update, text: str) -> None:
    """Envía texto plano (sin parse_mode) dividiéndolo si supera 4096 caracteres."""
    if not update.effective_chat:
        return
    for chunk in split_message(text):
        await update.message.reply_text(chunk)


async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Maneja el comando /start."""
    mensaje = (
        "¡Hola! Soy el asistente virtual del taller mecánico.\n\n"
        "Puedo responder consultas basadas en nuestras guías sobre:\n"
        "- Mantenimiento preventivo (aceite, filtros, bujías, fajas)\n"
        "- Frenos, neumáticos y batería\n"
        "- Luces del tablero, diagnóstico y revisión técnica (CITV)\n"
        "- Precios referenciales, garantías y seguridad en el taller\n\n"
        "Ejemplo de pregunta: \"¿Cada cuántos kilómetros debo cambiar el aceite?\"\n"
        "Usa /ayuda para ver los comandos disponibles."
    )
    await _send_plain_text(update, mensaje)


async def cmd_ayuda(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Maneja el comando /ayuda."""
    mensaje = (
        "Temas sobre los que puedo ayudarte:\n"
        "- Mantenimiento preventivo y kilometraje\n"
        "- Sistema de frenos, neumáticos y batería\n"
        "- Testigos del tablero, escaneo y CITV\n"
        "- Preguntas frecuentes, precios y garantías\n"
        "- Normas de seguridad del taller\n\n"
        "Comandos disponibles:\n"
        "/start - Mensaje de bienvenida y ejemplo\n"
        "/ayuda - Ver esta lista de temas y comandos\n"
        "/reiniciar - Borrar el historial de nuestra conversación"
    )
    await _send_plain_text(update, mensaje)


async def cmd_reiniciar(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Maneja el comando /reiniciar borrando el historial del chat actual."""
    if update.effective_chat:
        _historiales.pop(update.effective_chat.id, None)
    await _send_plain_text(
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
    """Procesa mensajes de texto enviando la consulta al núcleo RAG."""
    if not update.message or not update.effective_chat:
        return

    chat_id = update.effective_chat.id
    texto = (update.message.text or "").strip()
    if not texto:
        return

    now = time.monotonic()
    last_ts = _ultimo_mensaje_ts.get(chat_id, 0.0)
    if now - last_ts < ANTI_SPAM_SECONDS:
        await _send_plain_text(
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

        await _send_plain_text(update, respuesta)
    except Exception as exc:
        logger.exception("Error procesando mensaje en chat %s: %s", chat_id, exc)
        await _send_plain_text(
            update,
            "Ocurrió un error inesperado al atender tu consulta. Por favor intenta de nuevo.",
        )
    finally:
        stop_typing.set()
        await typing_task


async def handle_non_text(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Responde con un aviso breve ante mensajes que no son texto."""
    if not update.message:
        return
    await _send_plain_text(
        update,
        "Por ahora solo entiendo texto. Por favor, escríbeme tu consulta sobre el taller.",
    )


async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Loguea errores globales de Telegram sin detener el bot."""
    logger.exception("Excepción no controlada en Telegram: %s", context.error)


def main() -> None:
    """Inicializa y ejecuta el bot de Telegram en modo polling."""
    token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    if not token:
        raise RuntimeError(
            "TELEGRAM_BOT_TOKEN no está configurado. Agrégalo en tu archivo .env."
        )

    app = Application.builder().token(token).build()
    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("ayuda", cmd_ayuda))
    app.add_handler(CommandHandler("reiniciar", cmd_reiniciar))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))
    app.add_handler(MessageHandler(~filters.TEXT & ~filters.COMMAND, handle_non_text))
    app.add_error_handler(error_handler)

    logger.info("Bot de Telegram iniciado en modo polling...")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
