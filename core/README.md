# Módulo `core/` — Núcleo RAG

Contiene la ingesta de manuales, recuperación semántica en ChromaDB y generación de respuestas con Gemini (`google-genai`).

## Ingesta de documentos

Coloca los manuales (`.pdf` o `.md`) en `docs_fuente/` y ejecuta desde la raíz del repositorio:

```bash
python -m core.ingest --rebuild
```

Esto crea/reconstruye el índice vectorial en `index/chroma_db/` usando `gemini-embedding-001` y distancia `cosine`.

## Prueba por terminal (CLI)

```bash
python -m core.cli
```

Comandos disponibles dentro de la CLI:
- `/reset`: borra el historial de la conversación actual.
- `/salir`: cierra el programa.

Para ver las distancias de recuperación y si se activó el fallback en consola:

```powershell
$env:LOG_LEVEL="DEBUG"; python -m core.cli
```
