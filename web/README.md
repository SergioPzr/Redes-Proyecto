# Módulo `web/` — Backend FastAPI

Expone la API REST del asistente Andes Motor (`core.chatbot.responder`, SQLite `data/taller.db` y precios de combustible) y sirve el frontend compilado desde `frontend/dist/`.

## Endpoints principales

- `GET /health`: estado del servicio.
- `POST /chat`: chat conversacional (`{"session_id", "message"}`) con historial de 4 turnos y rate limit por IP (20 req/min).
- `POST /reset`: reinicia el historial de la sesión.
- `GET /api/mantenimientos`: consulta registros en SQLite (acepta `?placa=XYZ`).
- `POST /api/citas`: agenda una cita en SQLite y envía correo de confirmación.
- `GET /api/combustible`: devuelve precios referenciales de combustible en Lima.

## Ejecución local

### Producción (sirviendo `frontend/dist/`)
```bash
uvicorn web.app:app --reload
```
Luego abre `http://127.0.0.1:8000`.

### Desarrollo (Backend + Vite)
Terminal 1:
```bash
uvicorn web.app:app --reload
```
Terminal 2:
```bash
cd frontend
npm run dev
```
Luego abre `http://localhost:5173`.
