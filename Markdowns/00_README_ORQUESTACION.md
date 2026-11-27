# 00 · Orquestación: Chatbot de Taller Mecánico (RAG)

> **Este archivo se adjunta como contexto a TODOS los agentes.** Los demás briefs (01–06) son específicos de cada pieza.

## 1. Objetivo
Chatbot para un taller mecánico que **solo responde con información de los manuales/guías** que le damos (RAG). Dos interfaces sobre el mismo "cerebro":
1. Web simple (chat).
2. Bot de Telegram.

Proyecto del curso de Redes Neuronales (URP). Base técnica: los notebooks de clase (`Agente_IA_2026.ipynb`, `RAG_silabus_min.ipynb`): Gemini + ChromaDB.

## 2. Reglas de alcance
- El bot **no inventa**: si la respuesta no está en las fuentes, dice que no la tiene y sugiere contactar al taller.
- El bot **rechaza** temas fuera del taller (política, deportes, tareas, etc.).
- Interfaz **simple**: sin login, sin base de datos de usuarios, sin pagos.

## 3. Arquitectura

```
proyecto/
├── docs_fuente/          # manuales y guías (.md / .pdf)  ← lo llena el humano (brief 04)
├── core/                 # EL CEREBRO (brief 01)
│   ├── config.py
│   ├── prompts.py
│   ├── ingest.py         # docs_fuente → índice Chroma
│   ├── retriever.py
│   ├── chatbot.py        # responder()
│   └── cli.py            # prueba por terminal
├── index/chroma_db/      # índice persistido (se commitea)
├── web/                  # brief 02
│   ├── app.py
│   └── static/index.html
├── bot_telegram/         # brief 03  (¡NO llamar la carpeta "telegram"!, choca con la librería)
│   └── bot.py
├── eval/                 # brief 05
│   ├── preguntas.csv
│   └── run_eval.py
├── .env.example
├── .gitignore            # incluye .env
├── requirements.txt
└── README.md
```

**Regla de oro:** `web/` y `bot_telegram/` **no contienen lógica de IA**. Solo importan y llaman `responder()`.

## 4. Contrato (no se cambia sin avisar al orquestador)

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

**STUB inicial** (se crea el día 1 para que web y Telegram avancen sin esperar al core):

```python
# core/chatbot.py  (STUB — el agente del core lo reemplaza)
def responder(pregunta: str, historial: list[dict] | None = None) -> str:
    return f"[STUB] Recibí: {pregunta}"
```

Quien llama (web/Telegram) es responsable de guardar y recortar el historial (últimos 4 turnos = 8 mensajes).

## 5. Variables de entorno (`.env`, nunca en el repo)
```
GEMINI_API_KEY=
GEMINI_MODEL=gemini-3.1-flash-lite     # el que ya funcionó en clase
TELEGRAM_BOT_TOKEN=
TALLER_CONTACTO=Tel. 999 999 999 / WhatsApp 999 999 999   # ejemplo ficticio
```
Colab: usar *Secrets*. Proyecto: `python-dotenv`.

## 6. Stack
Python 3.11+, `google-genai` (**no** `google-generativeai`, está obsoleto), `chromadb`, `pypdf`, `python-dotenv`, `fastapi`, `uvicorn`, `python-telegram-bot` (v20+, async).

## 7. Flujo de Git
- `main`: solo código que funciona.
- Una rama por agente: `feat/core`, `feat/web`, `feat/telegram`, `feat/eval`.
- Cada agente **solo toca su carpeta** (ver "Archivos permitidos" en su brief). Los merges los hacen los humanos.
- Commits pequeños con mensajes claros.

## 8. Orden de ejecución
1. **Día 1:** crear estructura de carpetas + stub + `.env.example` + `.gitignore` (humano/orquestador).
2. **En paralelo:** guías (04) · core (01) · web (02) · Telegram (03).
3. **Integrar:** reemplazar stub por el core real, reindexar con las guías finales.
4. **Evaluar (05)** y calibrar umbral/prompt/chunks.
5. **Opcional (06)** clasificador, solo si la rúbrica lo pide.
6. **Informe + demo.**

## 9. Definición de terminado
- [ ] `python -m core.cli` responde bien a 5 preguntas de prueba.
- [ ] Web funcionando local y (si se pide) desplegada.
- [ ] Bot de Telegram responde por mensaje.
- [ ] Evaluación corrida con tabla de resultados.
- [ ] Ninguna clave en el repo.
- [ ] README con instrucciones de ejecución.

## 10. Checklist del informe/demo
- Arquitectura (diagrama del flujo: pregunta → embedding → Chroma → contexto → Gemini → respuesta).
- Fuentes usadas (reales vs generadas, con marca/año/URL).
- Decisiones técnicas (chunking, embeddings, umbral).
- Resultados de evaluación (tabla por categoría).
- Limitaciones y trabajo futuro.
- Capturas de web y Telegram.

## 11. Seguridad
- Si una API key o token se pegó alguna vez en un notebook o chat: **revocar y regenerar**.
- `.env` en `.gitignore` desde el primer commit.
