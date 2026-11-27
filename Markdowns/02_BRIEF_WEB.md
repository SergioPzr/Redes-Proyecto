# 02 · Brief: WEB SIMPLE

**Contexto obligatorio:** leer `00_README_ORQUESTACION.md`.
**Dependencia:** `core/chatbot.py` puede ser el **STUB** (ver README §4). No esperar al core real.

## Objetivo
Una página de chat sencilla y presentable + un backend mínimo que llame a `responder()`.

## Archivos permitidos
`web/*` y, si hace falta, líneas de `requirements.txt` (solo `fastapi`, `uvicorn`). **No tocar `core/`.**

## Backend (`web/app.py`, FastAPI)
- `GET /` → sirve `web/static/index.html`.
- `POST /chat` → body `{"session_id": str, "message": str}` → `{"reply": str}`.
  - Validar: mensaje no vacío, máximo ~500 caracteres.
  - Historial por `session_id` en un `dict` en memoria, **últimos 4 turnos (8 mensajes)**, formato `[{"role","content"}]`.
  - Llamar `responder(message, historial)` en un hilo (`run_in_threadpool`) para no bloquear.
  - Guardar el turno solo si la llamada fue exitosa.
- `POST /reset` → `{"session_id"}` borra el historial.
- `GET /health` → `{"status": "ok"}`.
- Límite simple por IP (p. ej. 20 mensajes/min) para no agotar la cuota gratuita de Gemini.
- Ejecución: `uvicorn web.app:app --reload`.

## Frontend (`web/static/index.html`, un solo archivo con CSS y JS inline)
- Cabecera con nombre del taller (placeholder editable) y subtítulo.
- Burbujas usuario/bot, scroll automático, indicador "escribiendo…".
- Enter envía; Shift+Enter salto de línea; botón deshabilitado mientras espera.
- 3–4 **chips de sugerencia** clicables ("¿Cada cuánto cambio el aceite?", "¿Qué significa la luz de batería?", "Horarios y ubicación").
- Botón "Nueva conversación" (llama a `/reset`).
- `session_id` con `crypto.randomUUID()` guardado en `sessionStorage`.
- **Seguridad:** insertar texto del bot con `textContent` (o escapar HTML). Nunca `innerHTML` con contenido del modelo.
- Responsive (se usa desde celular), contraste legible. Diseño limpio, sin librerías pesadas.
- Mensaje de error amable si falla la red.

## Despliegue (solo si el curso lo pide)
- Opción recomendada: **Render** (plan gratuito). Start command: `uvicorn web.app:app --host 0.0.0.0 --port $PORT`. Variables de entorno en el panel. Se "duerme" tras inactividad (aviso: primera carga lenta).
- Alternativa: Hugging Face Spaces (Docker).
- Para demo rápida: correr local + túnel (ngrok / cloudflared).
- Requisito: la carpeta `index/chroma_db/` debe estar en el repo (o reconstruirse al arrancar).

## Prohibido
- Lógica de IA, prompts o acceso a Chroma/Gemini en `web/`.
- Login, base de datos, frameworks de frontend con build (React/Vite). Es **simple**.
- Claves en el código o en el HTML.

## Criterios de aceptación
1. Con el stub: escribir un mensaje y ver `[STUB] Recibí: ...`.
2. Funciona en móvil (probar en DevTools).
3. El historial se mantiene por sesión y "Nueva conversación" lo limpia.
4. Pegar `<script>alert(1)</script>` como mensaje no ejecuta nada.
5. README corto en `web/` con cómo correrlo.
