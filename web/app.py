"""Backend FastAPI para la aplicación web Andes Motor y Webhook de Telegram."""

from collections import defaultdict, deque
from contextlib import asynccontextmanager
import logging
import os
import time

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from telegram import Update

from bot_telegram.bot import create_application
from core.chatbot import responder
from core.config import BASE_DIR, HISTORY_TURNS
from core.database import (
    buscar_por_placa,
    eliminar_mantenimiento,
    init_db,
    listar_todos,
    obtener_por_id,
)
from core.tools import (
    obtener_precios_combustible_data,
    registrar_mantenimiento,
    reprogramar_o_actualizar_mantenimiento,
)

logger = logging.getLogger(__name__)

FRONTEND_DIST_DIR = BASE_DIR / "frontend" / "dist"
MAX_HISTORY_MESSAGES = HISTORY_TURNS * 2
RATE_LIMIT_MAX_REQ = 20
RATE_LIMIT_WINDOW_SEC = 60.0

_historiales: dict[str, list[dict]] = {}
_rate_limit_buckets: dict[str, deque[float]] = defaultdict(deque)


class ChatRequest(BaseModel):
    session_id: str = Field(..., min_length=1, max_length=128)
    message: str = Field(..., min_length=1, max_length=1500)


class ResetRequest(BaseModel):
    session_id: str = Field(..., min_length=1, max_length=128)


class CitaRequest(BaseModel):
    placa: str = Field(..., min_length=3, max_length=20)
    cliente: str = Field(..., min_length=2, max_length=120)
    email: str = Field(..., min_length=5, max_length=150)
    servicio: str = Field(..., min_length=3, max_length=200)
    fecha_cita: str = Field(..., min_length=4, max_length=60)
    kilometraje: int = Field(default=0, ge=0)
    vehiculo: str = Field(default="No especificado", max_length=120)


class ActualizarCitaRequest(BaseModel):
    nueva_fecha: str | None = Field(default="", max_length=60)
    nuevo_estado: str | None = Field(default="", max_length=40)
    observaciones: str | None = Field(default="", max_length=300)


def _check_rate_limit(client_ip: str) -> None:
    """Aplica límite de 20 mensajes por minuto por IP en /chat."""
    now = time.monotonic()
    bucket = _rate_limit_buckets[client_ip]
    while bucket and (now - bucket[0]) > RATE_LIMIT_WINDOW_SEC:
        bucket.popleft()
    if len(bucket) >= RATE_LIMIT_MAX_REQ:
        raise HTTPException(
            status_code=429,
            detail="Has alcanzado el límite de 20 mensajes por minuto. Intenta en unos segundos.",
        )
    bucket.append(now)


@asynccontextmanager
async def lifespan(fastapi_app: FastAPI):
    """Inicializa SQLite y el bot de Telegram en modo webhook al arrancar FastAPI."""
    init_db()

    telegram_token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    render_url = os.getenv("RENDER_EXTERNAL_URL", "").strip().rstrip("/")
    ptb_app = None

    if telegram_token:
        try:
            candidate_app = create_application(token=telegram_token, for_webhook=True)
            await candidate_app.initialize()
            await candidate_app.start()
            ptb_app = candidate_app
            fastapi_app.state.telegram_app = ptb_app

            if render_url:
                webhook_url = f"{render_url}/telegram/webhook"
                await ptb_app.bot.set_webhook(
                    url=webhook_url,
                    allowed_updates=Update.ALL_TYPES,
                )
                logger.info("Webhook de Telegram registrado en %s", webhook_url)
            else:
                logger.info(
                    "RENDER_EXTERNAL_URL no definida (modo local): /telegram/webhook listo sin registro automático."
                )
        except Exception as exc:
            fastapi_app.state.telegram_app = None
            logger.warning("No se pudo inicializar el bot de Telegram en FastAPI: %s", exc)
    else:
        fastapi_app.state.telegram_app = None
        logger.info("TELEGRAM_BOT_TOKEN no definido: bot de Telegram desactivado en FastAPI.")

    try:
        yield
    finally:
        if ptb_app is not None:
            await ptb_app.stop()
            await ptb_app.shutdown()


app = FastAPI(
    title="Andes Motor — Asistente Técnico RAG API",
    version="2.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health() -> dict[str, str]:
    """Endpoint de verificación de estado del servicio."""
    return {"status": "ok"}


@app.post("/telegram/webhook")
async def telegram_webhook(request: Request) -> dict[str, bool]:
    """Recibe las actualizaciones JSON de Telegram y las procesa mediante PTB Application."""
    ptb_app = getattr(request.app.state, "telegram_app", None)
    if ptb_app is None:
        raise HTTPException(
            status_code=503,
            detail="Bot de Telegram no configurado (falta TELEGRAM_BOT_TOKEN).",
        )

    try:
        payload = await request.json()
        update = Update.de_json(payload, ptb_app.bot)
        await ptb_app.process_update(update)
    except Exception as exc:
        logger.exception("Error procesando webhook de Telegram: %s", exc)
        raise HTTPException(status_code=400, detail="Actualización de Telegram inválida.") from exc

    return {"ok": True}


@app.post("/chat")
async def chat(payload: ChatRequest, request: Request) -> dict[str, str]:
    """Atiende una consulta conversacional del usuario usando el núcleo RAG + Tools."""
    client_ip = request.client.host if request.client else "unknown"
    _check_rate_limit(client_ip)

    mensaje = payload.message.strip()
    if not mensaje:
        raise HTTPException(status_code=400, detail="El mensaje no puede estar vacío.")

    session_id = payload.session_id.strip()
    historial = list(_historiales.get(session_id, []))

    reply = await run_in_threadpool(responder, mensaje, historial)

    nuevo_historial = historial + [
        {"role": "user", "content": mensaje},
        {"role": "assistant", "content": reply},
    ]
    _historiales[session_id] = nuevo_historial[-MAX_HISTORY_MESSAGES:]
    return {"reply": reply}


@app.post("/reset")
async def reset_chat(payload: ResetRequest) -> dict[str, str]:
    """Limpia el historial de conversación de la sesión indicada."""
    _historiales.pop(payload.session_id.strip(), None)
    return {"status": "ok"}


@app.get("/api/mantenimientos")
async def get_mantenimientos(
    placa: str | None = Query(default=None, description="Filtrar por placa del vehículo"),
) -> dict:
    """Lista mantenimientos desde SQLite, con filtro opcional por placa."""
    if placa and placa.strip():
        placa_clean = placa.strip().upper()
        items = await run_in_threadpool(buscar_por_placa, placa_clean)
        if not items:
            todos = await run_in_threadpool(listar_todos, 100)
            items = [r for r in todos if placa_clean in r["placa"].upper()]
    else:
        items = await run_in_threadpool(listar_todos, 50)
    return {"items": items}


@app.post("/api/citas")
async def crear_cita(payload: CitaRequest) -> dict:
    """Registra una cita desde el formulario web y envía correo de confirmación."""
    if "@" not in payload.email:
        raise HTTPException(status_code=400, detail="Ingresa un correo electrónico válido.")

    mensaje = await run_in_threadpool(
        registrar_mantenimiento,
        payload.placa,
        payload.cliente,
        payload.email,
        payload.servicio,
        payload.fecha_cita,
        payload.kilometraje,
        payload.vehiculo,
    )
    items = await run_in_threadpool(listar_todos, 50)
    return {"status": "ok", "message": mensaje, "items": items}


@app.patch("/api/mantenimientos/{registro_id}")
async def actualizar_cita(registro_id: int, payload: ActualizarCitaRequest) -> dict:
    """Reprograma o cambia el estado de un mantenimiento y envía correo automático."""
    existente = await run_in_threadpool(obtener_por_id, registro_id)
    if not existente:
        raise HTTPException(status_code=404, detail="Registro de mantenimiento no encontrado.")

    mensaje = await run_in_threadpool(
        reprogramar_o_actualizar_mantenimiento,
        existente["placa"],
        payload.nueva_fecha or "",
        payload.nuevo_estado or "",
        payload.observaciones or "",
        registro_id,
    )
    items = await run_in_threadpool(listar_todos, 50)
    return {"status": "ok", "message": mensaje, "items": items}


@app.delete("/api/mantenimientos/{registro_id}")
async def borrar_cita(registro_id: int) -> dict:
    """Elimina un registro de mantenimiento por ID."""
    deleted = await run_in_threadpool(eliminar_mantenimiento, registro_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Registro de mantenimiento no encontrado.")
    items = await run_in_threadpool(listar_todos, 50)
    return {"status": "ok", "items": items}


@app.get("/api/combustible")
async def get_combustible() -> dict:
    """Devuelve los precios referenciales actuales de combustible en Lima."""
    return obtener_precios_combustible_data()


if FRONTEND_DIST_DIR.is_dir():
    assets_dir = FRONTEND_DIST_DIR / "assets"
    if assets_dir.is_dir():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

    dist_root = FRONTEND_DIST_DIR.resolve()

    @app.get("/{full_path:path}")
    async def serve_spa(full_path: str):
        """Sirve archivos estáticos de frontend/dist o index.html para rutas SPA."""
        candidate = (dist_root / full_path).resolve()
        if full_path and candidate.is_relative_to(dist_root) and candidate.is_file():
            return FileResponse(str(candidate))
        return FileResponse(str(dist_root / "index.html"))
