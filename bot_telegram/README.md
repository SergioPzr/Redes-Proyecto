# Módulo `bot_telegram/` — Bot de Telegram

Interfaz asíncrona sobre `python-telegram-bot` (v20+) que conecta los mensajes de Telegram con `core.chatbot.responder()`.

## Requisitos

1. Haber creado un bot con `@BotFather` en Telegram y copiado el token.
2. Tener configurado `TELEGRAM_BOT_TOKEN` (y `GEMINI_API_KEY`) en el archivo `.env` en la raíz del proyecto.
3. Haber ejecutado la ingesta al menos una vez (`python -m core.ingest --rebuild`).

## Ejecución

Desde la raíz del repositorio y con el entorno virtual activo:

```bash
python -m bot_telegram.bot
```

> Nota: ejecuta solo **una** instancia del bot a la vez con el mismo token para evitar el error `Conflict`.

## Comandos del bot

- `/start`: muestra la bienvenida y un ejemplo de pregunta.
- `/ayuda`: lista los temas y comandos disponibles.
- `/reiniciar`: limpia el historial de los últimos 4 turnos para ese chat.
