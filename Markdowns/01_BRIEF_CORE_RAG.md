# 01 · Brief: CORE RAG + SQLite + Function Calling

**Contexto obligatorio:** leer `00_README_ORQUESTACION.md` antes de empezar.

## Objetivo
Construir `core/`: ingesta de documentos a ChromaDB, persistencia en SQLite (`data/taller.db`), herramientas de Function Calling (`core/tools.py`) y función `responder()` combinando RAG y Tools.

## Archivos del módulo
`core/config.py`, `core/database.py`, `core/embeddings.py`, `core/tools.py`, `core/prompts.py`, `core/ingest.py`, `core/retriever.py`, `core/chatbot.py`, `core/cli.py`.

## Componentes implementados

### 1. `core/config.py`
Carga `.env` y define constantes:
- `CHUNK_SIZE = 600` (caracteres)
- `CHUNK_OVERLAP = 100` (caracteres)
- `TOP_K = 4`
- `MAX_DIST = 0.55`
- `HISTORY_TURNS = 4`
- `INDEX_PATH = "./index/chroma_db"`
- `COLLECTION = "taller"`
- `DB_PATH = "./data/taller.db"`
- Variables opcionales SMTP: `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`.

### 2. `core/database.py`
Usa `sqlite3` apuntando a `data/taller.db`:
- Tabla `mantenimientos` (`id`, `placa`, `vehiculo`, `cliente`, `email`, `servicio`, `kilometraje`, `fecha_cita`, `estado`, `observaciones`, `creado_en`).
- `init_db()`: crea la tabla e inserta 4 registros iniciales si está vacía (`B7X-914`, `V2M-482`, `ABC-123`, `F9K-305`).
- CRUD: `buscar_por_placa(placa)`, `listar_todos(limite=20)` e `insertar_mantenimiento(...)`.

### 3. `core/tools.py`
4 funciones tipadas con docstrings en español para `google-genai` Function Calling:
1. `consultar_mantenimiento(placa: str) -> str`
2. `registrar_mantenimiento(placa, cliente, email, servicio, fecha_cita, kilometraje=0, vehiculo="No especificado") -> str` (inserta en SQLite y llama automáticamente a `enviar_correo_confirmacion`)
3. `consultar_precios_combustible(tipo_combustible: str = "todos") -> str`
4. `enviar_correo_confirmacion(destinatario: str, asunto: str, detalle: str) -> str` (envío real por `smtplib` si hay credenciales en `.env`, o modo simulado en consola sin lanzar error).

### 4. `core/ingest.py` y `core/retriever.py`
- Lee `.md` y `.pdf` de `docs_fuente/`.
- Chunking por encabezados y oraciones respetando `CHUNK_SIZE` y `CHUNK_OVERLAP` en caracteres.
- Embeddings multilingües `gemini-embedding-001` vía `google-genai` con backoff ante errores 429.
- Colección ChromaDB con `{"hnsw:space": "cosine"}`.

### 5. `core/chatbot.py` → `responder(pregunta, historial=None) -> str`
1. Saludos y agradecimientos cortos por regex sin RAG ni LLM.
2. Recuperación semántica en ChromaDB (`buscar()`, `distance <= MAX_DIST`).
3. Llamada a `client.models.generate_content` con `GEMINI_MODEL`, `system_instruction=SYSTEM_PROMPT`, `temperature=0.2` y `tools=AGENT_TOOLS`.
4. `historial` limpio (sin contexto RAG) recortado a los últimos 4 turnos.
5. `try/except` global: nunca lanza excepción.
