# Chatbot de Taller Mecánico (RAG)

Asistente virtual para taller mecánico basado en RAG (Retrieval-Augmented Generation) con **Gemini** (`google-genai`) y **ChromaDB**. Responde exclusivamente a partir de los manuales y guías técnicas almacenados en `docs_fuente/`, y expone interfaces por CLI y Telegram.

## Estructura del proyecto

```text
Redes-Proyecto/
├── docs_fuente/          # Manuales y guías fuente (.pdf / .md)
├── core/                 # Núcleo RAG (ingesta, recuperación, chatbot, CLI)
├── index/chroma_db/      # Índice vectorial persistido en ChromaDB
├── bot_telegram/         # Bot de Telegram (python-telegram-bot v20+ async)
├── web/                  # Interfaz web (próxima entrega)
│   └── static/
├── eval/                 # Evaluación de calidad RAG (próxima entrega)
├── .env.example          # Plantilla de variables de entorno
├── .gitignore
├── requirements.txt
└── README.md
```

## Requisitos previos

- Python 3.11+
- Una API key de Google Gemini (`GEMINI_API_KEY`)
- Un token de bot de Telegram (`TELEGRAM_BOT_TOKEN`) creado con `@BotFather`

## Instalación

1. Crear y activar el entorno virtual:

   **Windows (PowerShell):**
   ```powershell
   py -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

   **Linux / macOS:**
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

2. Instalar las dependencias:
   ```bash
   pip install -r requirements.txt
   ```

3. Configurar variables de entorno:
   ```powershell
   Copy-Item .env.example .env
   ```
   Edita `.env` y completa `GEMINI_API_KEY`, `TELEGRAM_BOT_TOKEN` y `TALLER_CONTACTO`.

## Uso

### 1. Indexar documentos (`docs_fuente/`)
```bash
python -m core.ingest --rebuild
```

### 2. Probar el chatbot por terminal (CLI)
```bash
python -m core.cli
```

### 3. Ejecutar el bot de Telegram
```bash
python -m bot_telegram.bot
```
