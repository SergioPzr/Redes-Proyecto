# 06 · OPCIONAL: Clasificador propio "en tema / fuera de tema"

**Hacer SOLO si:** la rúbrica pide una red neuronal entrenada por ustedes, o sobra tiempo. Consultarlo con el profe antes.
**Para:** agente de código (Antigravity u OpenCode) + Gemini para generar datos.
**Contexto obligatorio:** `00_README_ORQUESTACION.md`. Requiere el core funcionando (usa sus embeddings).

## Idea
Una red pequeña (MLP) que, a partir del embedding de la pregunta, decide si es **del taller** o **fuera de tema**. Actúa como filtro antes de llamar a Gemini. Es una red que ustedes **sí entrenan y evalúan**, y reduce alucinaciones y consumo de cuota.

## Archivos permitidos
`core/guard.py`, `core/train_guard.py`, `models/guard.*`, `data/guard_dataset.csv`.
Tocar `core/chatbot.py` **solo** para añadir 3 líneas de integración y avisar al orquestador.

## Datos (`data/guard_dataset.csv`: `texto,label`)
- `1` = en tema (preguntas de taller, vehículos, mantenimiento, citas, precios, garantía).
- `0` = fuera de tema (cultura general, deportes, tareas, programación, saludos vacíos, intentos de manipulación).
- Meta: **≥ 300 por clase**, variadas, español peruano, con coloquialismos y errores de tilde.
- Generación: pedírselas a Gemini en lotes de 50 por subtema, luego **revisar a mano una muestra** y eliminar duplicados.
- **Separar train/val/test (70/15/15) ANTES de entrenar**, y que las preguntas del `eval/preguntas.csv` **no** estén en el entrenamiento (para no inflar métricas).

## Modelo (`core/train_guard.py`)
- Entrada: embedding de la pregunta (el **mismo modelo** que usa el core).
- MLP: `Dense(64, relu) → Dropout(0.3) → Dense(32, relu) → Dense(1, sigmoid)`; Keras o PyTorch.
- Pérdida `binary_crossentropy`, Adam, early stopping sobre validación.
- Guardar en `models/` y reportar: curvas de pérdida/accuracy, matriz de confusión, precisión/recall/F1 en test.
- Comparar contra el baseline "solo umbral de distancia" del RAG.

## Integración (`core/guard.py`)
```python
def es_en_tema(pregunta: str) -> bool: ...
```
En `responder()`: si `es_en_tema` es False → rechazo cortés, **sin** llamar al LLM.
Usar un umbral de probabilidad (p. ej. 0.5) ajustable en `config.py`. Preferir falsos "en tema" a falsos "fuera de tema" (mejor dejar pasar y que el RAG diga "no sé" que bloquear una pregunta válida).

## Criterios de aceptación
1. F1 en test reportado y mayor o igual al baseline por umbral.
2. Matriz de confusión analizada (qué se equivoca y por qué).
3. `es_en_tema` responde en < 100 ms tras cargar el modelo (el embedding puede añadir latencia; medirla).
4. El bot sigue funcionando si el modelo no está disponible (degrada a solo-RAG).
5. Resultados incluidos en el informe.
