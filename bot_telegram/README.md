# Módulo `bot_telegram/` — Bot de Telegram

Interfaz asíncrona sobre `python-telegram-bot` (v20+) conectada directamente a `core.chatbot.responder()` (RAG + SQLite + Tools + Gmail).

## Modos de ejecución

### 1. Integrado en FastAPI vía Webhook (Recomendado para Render)
El servidor `web/app.py` inicializa el bot automáticamente y expone `POST /telegram/webhook`.
- Si `RENDER_EXTERNAL_URL` y `TELEGRAM_BOT_TOKEN` están configurados en el entorno, registra el webhook automáticamente al arrancar (`{RENDER_EXTERNAL_URL}/telegram/webhook`).
- Comparte en tiempo real la misma base de datos SQLite (`data/taller.db`) con la aplicación web.

### 2. Modo Polling independiente (Solo desarrollo local)
```bash
python -m bot_telegram.bot
```
> Nota: No ejecutes polling local al mismo tiempo que el webhook en producción con el mismo token para evitar conflictos en la API de Telegram.

## Comandos del bot

- `/start`: muestra la bienvenida y ejemplos de consulta.
- `/ayuda`: lista los temas, funciones y comandos disponibles.
- `/reiniciar`: limpia el historial de los últimos 4 turnos para ese chat.
