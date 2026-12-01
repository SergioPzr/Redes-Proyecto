# 00 · Orquestación: Agente de Mantenimiento Vehicular (RAG + SQLite + Tools)

> **Este archivo se adjunta como contexto a TODOS los agentes.** Los demás briefs (01–06) son específicos de cada pieza.

## 1. Objetivo
Agente virtual para **Andes Motor** que combina:
1. **RAG sobre manuales técnicos** (`docs_fuente/` → ChromaDB): responde preguntas técnicas, precios referenciales, garantías y seguridad citando la guía fuente.
2. **Function Calling (Tools)** con **SQLite** (`data/taller.db`): consulta historial por placa, agenda citas de mantenimiento con envío de confirmación por correo (`smtplib`), y consulta precios de combustible en Lima.

Dos interfaces sobre el mismo "cerebro" (`core/`):
1. **Aplicación Web Full-Stack:** Backend FastAPI (`web/app.py`) + Frontend React/Vite/Tailwind (`frontend/`).
2. **Bot de Telegram:** (`bot_telegram/bot.py`).

Proyecto del curso de Redes Neuronales (URP) — Tema B: Agente de mantenimiento vehicular.

## 2. Reglas de alcance
- El bot **no inventa**: para dudas técnicas responde únicamente con el contexto recuperado de las guías; si no hay respuesta ni herramienta aplicable, sugiere contactar al taller.
- El bot **rechaza** temas fuera del taller (política, deportes, tareas, etc.).
- Para agendar una cita (`registrar_mantenimiento`), solicita amablemente los datos obligatorios faltantes (placa, nombre, correo, servicio y fecha).

## 3. Arquitectura

```text
Redes-Proyecto/
├── docs_fuente/          # manuales y guías PDF/MD
├── data/                 # base de datos SQLite (taller.db)
├── core/                 # EL CEREBRO (RAG + SQLite + Tools)
│   ├── config.py
│   ├── database.py       # CRUD SQLite (tabla mantenimientos)
│   ├── embeddings.py     # cliente google-genai + embeddings con backoff
│   ├── tools.py          # 4 tools para Function Calling + SMTP
│   ├── prompts.py
│   ├── ingest.py         # docs_fuente → índice Chroma
│   ├── retriever.py
│   ├── chatbot.py        # responder() con RAG + Tools
│   └── cli.py            # prueba por terminal
├── index/chroma_db/      # índice vectorial persistido
├── web/                  # Backend FastAPI
│   ├── __init__.py
│   └── app.py            # API REST + sirve frontend/dist/
├── frontend/             # Frontend React + Vite + Tailwind CSS
│   ├── index.html
│   ├── package.json
│   └── src/
├── bot_telegram/         # Bot de Telegram (consume responder() sin cambios)
│   └── bot.py
├── eval/
├── .env.example
├── .gitignore            # incluye .env y node_modules/
├── requirements.txt
└── README.md
```

**Regla de oro:** `web/`, `frontend/` y `bot_telegram/` **no contienen lógica de IA**. Solo consumen `core.chatbot.responder()` (y los endpoints de `web/app.py` para SQLite/combustible).

## 4. Contrato (no se cambia)

```python
# core/chatbot.py
def responder(pregunta: str, historial: list[dict] | None = None) -> str:
    """
    historial: lista de turnos previos, formato
               [{"role": "user" | "assistant", "content": "..."}]
               (solo texto limpio, sin contexto RAG).
    Devuelve: texto plano de la respuesta. Nunca lanza excepción:
              ante error devuelve un mensaje amigable.
    """
```

Quien llama (`web/app.py` y `bot_telegram/bot.py`) es responsable de guardar y recortar el historial (últimos 4 turnos = 8 mensajes).

## 5. Variables de entorno (`.env`, nunca en el repo)
```env
GEMINI_API_KEY=
GEMINI_MODEL=gemini-3.1-flash-lite
TELEGRAM_BOT_TOKEN=
TALLER_CONTACTO=Tel. 999 999 999 / WhatsApp 999 999 999

# Correo SMTP opcional para confirmación real de citas
SMTP_HOST=
SMTP_PORT=587
SMTP_USER=
SMTP_PASSWORD=
```

## 6. Stack
Python 3.11+, `google-genai` (**no** `google-generativeai`), `chromadb`, `pypdf`, `python-dotenv`, `sqlite3`, `fastapi`, `uvicorn`, `python-telegram-bot` (v20+, async), React + Vite + Tailwind CSS.
