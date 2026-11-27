# 04 · Generación de guías y manuales (fuentes del bot)

**Para:** Gemini Pro (Neon) o similar, **con supervisión humana**. Esto no es un brief de código.
**Resultado:** archivos `.md` en `docs_fuente/`, que luego indexa el core.

---

## A. Cómo usar este archivo (humanos)

1. **Definan el taller ficticio** (nombre, ciudad, horarios, servicios) y llenen la sección B.
2. Para cada documento de la lista (sección D):
   - Busquen la **fuente real** (manual de propietario de Toyota/Hyundai/Kia/Nissan, fichas técnicas de fabricantes de aceite/baterías/neumáticos, guías de seguridad vial, etc.).
   - Abran un **chat nuevo por documento**, peguen el **Prompt maestro** (sección C), adjunten/peguen la fuente real y pidan ese documento.
3. **Verifiquen** con el checklist (sección F) antes de guardar.
4. Anoten la fuente en el registro (sección G).

**Por qué un chat por documento:** con más de un tema por chat, el modelo mezcla datos e inventa más.
**Mezcla recomendada:** ≥ 3 documentos basados en PDFs reales de fabricantes + el resto generados a partir de info real pegada. Cuantas más fuentes reales, mejor para la nota.

---

## B. Datos del taller (llenar y pegar en `01_info_taller` y en cada chat)

```
Nombre: AutoTaller ______
Ciudad / dirección: ______ (ficticio)
Horario: Lun–Vie __:__ a __:__ · Sáb __:__ a __:__
Contacto: ______ (ficticio)
Marcas que atiende: Toyota, Hyundai, Kia, Nissan (ajustar)
Servicios: cambio de aceite y filtros, frenos, batería y sistema eléctrico,
           neumáticos/alineamiento/balanceo, diagnóstico (luces de tablero),
           mantenimiento por kilometraje, aire acondicionado, suspensión.
Moneda: soles (S/). Precios: "referenciales" y ficticios.
Garantía: ______ (ej. 30 días / 1000 km en mano de obra)
Formas de pago / citas: ______
```

---

## C. PROMPT MAESTRO (copiar y pegar en cada chat)

```
Eres un redactor técnico de manuales para un taller mecánico en Lima, Perú.
Vas a escribir UN documento en Markdown que servirá de base de conocimiento
de un chatbot (búsqueda por fragmentos).

REGLAS:
1. Usa ÚNICAMENTE la información de las FUENTES que te adjunto y los DATOS DEL
   TALLER. No uses conocimiento propio para cifras.
2. Si falta un dato técnico (torque, capacidad, intervalo, viscosidad, presión),
   escribe [POR VERIFICAR]. NO lo inventes ni lo estimes.
3. Cada sección debe ser AUTOSUFICIENTE: menciona el tema y el componente en
   el propio texto (no uses "como vimos arriba" ni "ver sección anterior"),
   porque cada sección se recuperará por separado.
4. Español claro, tono profesional y cercano. Unidades: km, litros, bar/psi, S/.
5. Formato: un H1 con el título, secciones con H2, párrafos cortos y listas
   simples. Evita tablas anchas. Cada sección de 80–200 palabras.
6. Longitud total: 500–900 palabras.
7. Incluye al final "## Preguntas frecuentes" con 5–8 preguntas y respuestas
   cortas, redactadas como las haría un cliente real.
8. Incluye "## Cuándo acudir al taller de inmediato" con señales de riesgo
   (si aplica al tema).
9. Termina con "## Fuente" indicando nombre y año del material usado.
10. Precios del taller: usa solo los de DATOS DEL TALLER y márcalos como
    "precio referencial".

PLANTILLA:
# {Título}
## Qué es / para qué sirve
## Cada cuánto se hace
## Señales de que lo necesitas
## Cómo lo hacemos en nuestro taller
## Precauciones
## Cuándo acudir al taller de inmediato
## Preguntas frecuentes
## Fuente

DOCUMENTO A REDACTAR: {NOMBRE DEL DOCUMENTO}
DATOS DEL TALLER: {pegar sección B}
FUENTES: {pegar texto / adjuntar PDF}
```

---

## D. Lista de documentos

| Archivo | Tema | Fuente real sugerida |
|---|---|---|
| `01_info_taller.md` | Horarios, ubicación, servicios, citas, pagos | Datos inventados por ustedes (sección B) |
| `02_cambio_aceite_filtros.md` | Aceite, viscosidad, filtros, intervalos | Manual de propietario + ficha de fabricante de aceite |
| `03_frenos.md` | Pastillas, discos, líquido, ruidos | Manual de propietario + guía de fabricante de frenos |
| `04_bateria_sistema_electrico.md` | Batería, alternador, arranque | Ficha de fabricante de baterías |
| `05_neumaticos_alineamiento.md` | Presión, rotación, desgaste, balanceo | Manual de propietario + guía de fabricante de neumáticos |
| `06_luces_del_tablero.md` | Significado de testigos | Manual de propietario (sección de indicadores) |
| `07_mantenimiento_por_kilometraje.md` | Plan 5k/10k/20k/40k km | Plan de mantenimiento del fabricante |
| `08_refrigeracion_aire_acondicionado.md` | Refrigerante, radiador, A/C | Manual de propietario |
| `09_diagnostico_ruidos_vibraciones.md` | Qué puede significar cada ruido | Guía técnica general (citar) |
| `10_garantia_y_politicas.md` | Garantía, devoluciones, repuestos | Inventado por ustedes |
| `11_faq_precios_citas.md` | Preguntas comunes + precios referenciales | Inventado por ustedes |
| `12_glosario.md` | Términos mecánicos explicados simple | Fuentes técnicas citadas |

Tip: 10–12 documentos bien hechos bastan. Si el tiempo apremia, prioricen 01–07 y 10–11.

---

## E. Cómo pedir variantes
- "Reescribe la sección X más corta y autosuficiente."
- "Marca con [POR VERIFICAR] toda cifra que no esté literalmente en la fuente."
- "Lista las afirmaciones del documento que NO aparecen en la fuente."  ← útil como auditoría

---

## F. Checklist de verificación humana (antes de guardar)
- [ ] Todas las cifras (intervalos, viscosidades, presiones) están en la fuente real. Las `[POR VERIFICAR]` se resolvieron o se eliminaron.
- [ ] Ninguna sección depende de otra para entenderse.
- [ ] No hay precios inconsistentes entre documentos.
- [ ] Horarios/contacto coinciden con `01_info_taller.md`.
- [ ] Sin texto copiado literal de manuales con copyright (parafrasear; citar fuente).
- [ ] Nombre de archivo en minúsculas con guion bajo.

---

## G. Registro de fuentes (guardar como `docs_fuente/FUENTES.md` o aparte; sirve para el informe)

| Documento | Tipo (real / generado desde real / inventado) | Fuente (marca, año, URL) | Revisó |
|---|---|---|---|
| 02_cambio_aceite_filtros | generado desde real | Toyota Corolla 2020 manual propietario, URL | ______ |
