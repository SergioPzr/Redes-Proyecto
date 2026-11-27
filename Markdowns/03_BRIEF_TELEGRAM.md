# 03 · Brief: BOT DE TELEGRAM

**Contexto obligatorio:** leer `00_README_ORQUESTACION.md`.
**Dependencia:** `core/chatbot.py` puede ser el **STUB**. No esperar al core real.

## Prerrequisito humano (5 min)
1. En Telegram, hablar con **@BotFather** → `/newbot` → copiar el token.
2. Guardarlo en `.env` como `TELEGRAM_BOT_TOKEN`. **No pegarlo en chats con IA ni en el repo.**

## Objetivo
Bot que reciba mensajes de texto, llame `responder()` y devuelva la respuesta.

## Archivos permitidos
`bot_telegram/*` y líneas de `requirements.txt` (`python-telegram-bot`). **No tocar `core/`.**

> ⚠️ La carpeta se llama `bot_telegram/` a propósito: una carpeta llamada `telegram/` taparía la librería `python-telegram-bot` (que se importa como `telegram`).

## Especificación (`bot_telegram/bot.py`)
- `python-telegram-bot` **v20+ (async)**, modo **polling**.
- Comandos:
  - `/start`: bienvenida + qué puede responder + ejemplo de pregunta.
  - `/ayuda`: lista de temas y comandos.
  - `/reiniciar`: borra el historial del chat.
- Mensaje de texto → 
  1. enviar acción "escribiendo…" (`send_chat_action`),
  2. `await asyncio.to_thread(responder, texto, historial)` (la función es síncrona),
  3. responder.
- Historial por `chat_id` en un `dict`, **últimos 4 turnos**.
- Enviar **texto plano** (sin `parse_mode`): la salida del modelo puede romper Markdown/HTML de Telegram.
- Si la respuesta supera 4096 caracteres, partirla en varios mensajes.
- Ignorar mensajes no textuales con un aviso breve ("Por ahora solo entiendo texto").
- Manejo de errores: nunca dejar al usuario sin respuesta; loguear la excepción.
- Anti-spam simple: máximo ~1 mensaje cada 2 s por chat.
- Ejecución: `python -m bot_telegram.bot`.

## Hospedaje
- **Para la demo:** correr en una laptop encendida durante la presentación. Es lo más fiable.
- Opcional: VPS/servicio gratuito con proceso persistente. Render gratis **no** sirve para polling continuo (duerme).
- Solo **una** instancia corriendo a la vez (dos instancias con el mismo token dan error `Conflict`).

## Prohibido
- Lógica de IA/RAG en el bot.
- Token en el código.
- `parse_mode` Markdown con salida del modelo sin escapar.

## Criterios de aceptación
1. Con el stub: escribir en Telegram y recibir `[STUB] Recibí: ...`.
2. `/start`, `/ayuda`, `/reiniciar` funcionan.
3. Dos chats distintos no comparten historial.
4. Una respuesta larga llega partida correctamente.
5. README corto en `bot_telegram/` con cómo correrlo.
