# 02 · Brief: APLICACIÓN WEB FULL-STACK (FastAPI + React/Vite)

**Contexto obligatorio:** leer `00_README_ORQUESTACION.md`.

## Objetivo
Backend REST con FastAPI (`web/app.py`) y frontend moderno en React + Vite + Tailwind CSS (`frontend/`) sobre el diseño de Andes Motor.

## Backend (`web/app.py`, FastAPI)
- `CORS`: permite `http://localhost:5173` para desarrollo con Vite.
- `POST /chat`: body `{"session_id": str, "message": str}` → `{"reply": str}`.
  - Historial de los últimos 4 turnos en memoria por `session_id`.
  - Ejecuta `responder(message, historial)` con `run_in_threadpool`.
  - Rate limit por IP: 20 mensajes/minuto.
- `POST /reset`: borra el historial de la sesión.
- `GET /api/mantenimientos`: consulta SQLite (`?placa=XYZ` opcional).
- `POST /api/citas`: agenda una cita desde el formulario web ejecutando `registrar_mantenimiento` (SQLite + correo).
- `GET /api/combustible`: devuelve precios referenciales de combustible en Lima en JSON.
- `GET /health`: devuelve `{"status": "ok"}`.
- Sirve los archivos estáticos compilados de `frontend/dist/` con fallback a `index.html`.
- Ejecución: `uvicorn web.app:app --reload`.

## Frontend (`frontend/`, React + Vite + Tailwind CSS)
- Paleta: `#EA580C` (acento naranja), `#FAFAF9` (fondo cálido), `#E7E5E4` (bordes). Tipografías `Plus Jakarta Sans`, `Manrope` y `Material Symbols Outlined`.
- **Barra superior:** logo Andes Motor, 4 pestañas (`Resumen`, `Servicios y Tarifario`, `Historial por Placa`, `Manuales Técnicos`), botón `Agente Técnico` y botón `Nueva consulta`.
- **Pestaña `Resumen`:** buscador rápido por placa, tarjetas en vivo de precios de combustible y tabla de mantenimientos en SQLite (se refresca automáticamente tras cada respuesta del agente).
- **Pestaña `Servicios y Tarifario`:** catálogo de servicios de las guías PDF con botón "Agendar este servicio" que abre el chat con la consulta prellenada.
- **Pestaña `Historial por Placa`:** buscador + formulario completo (`POST /api/citas`) + tabla completa de SQLite.
- **Pestaña `Manuales Técnicos`:** detalle de los 5 manuales PDF indexados con chips de consulta rápida hacia el agente.
- **Drawer flotante (`Agente Técnico Andes Motor`):** estado compartido `isOpen`, `sessionStorage` (`crypto.randomUUID()`), chips clicables, indicador "escribiendo…" y renderizado seguro como texto plano.
- Compilación para producción: `cd frontend && npm run build` → genera `frontend/dist/`.
