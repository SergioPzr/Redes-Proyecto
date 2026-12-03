"""Herramientas (Function Calling) para consulta de placas, citas, combustible y correo."""

from email.message import EmailMessage
import html
import json
import logging
import smtplib
import socket
import urllib.request

from core.config import (
    BREVO_API_KEY,
    EMAIL_WEBHOOK_URL,
    RESEND_API_KEY,
    SMTP_HOST,
    SMTP_PASSWORD,
    SMTP_PORT,
    SMTP_USER,
)
from core.database import (
    actualizar_mantenimiento,
    buscar_por_placa,
    insertar_mantenimiento,
    listar_todos,
    obtener_por_id,
)

logger = logging.getLogger(__name__)

ESTADOS_VALIDOS = ("Agendado", "En proceso", "Inspección final", "Completado", "Cancelado")
_ESTADOS_MAP = {
    "agendado": "Agendado",
    "en proceso": "En proceso",
    "inspeccion final": "Inspección final",
    "inspección final": "Inspección final",
    "completado": "Completado",
    "cancelado": "Cancelado",
}

_PRECIOS_COMBUSTIBLE_LIMA = [
    {
        "tipo": "Gasolina Regular",
        "detalle": "90 octanos",
        "precio": 16.49,
        "unidad": "gal",
        "moneda": "S/",
    },
    {
        "tipo": "Gasolina Premium",
        "detalle": "95-97 octanos",
        "precio": 18.90,
        "unidad": "gal",
        "moneda": "S/",
    },
    {
        "tipo": "Diésel B5",
        "detalle": "S-50 Bajo azufre",
        "precio": 15.80,
        "unidad": "gal",
        "moneda": "S/",
    },
]


def obtener_precios_combustible_data() -> dict:
    """Devuelve la estructura de precios referenciales de combustible en Lima."""
    try:
        items = [dict(item) for item in _PRECIOS_COMBUSTIBLE_LIMA]
        return {
            "ciudad": "Lima Metropolitana",
            "moneda": "S/",
            "unidad": "galón",
            "fuente": "Referencia OSINERGMIN / Lima Metropolitana",
            "items": items,
        }
    except Exception as exc:
        logger.warning("Fallback en precios de combustible: %s", exc)
        return {
            "ciudad": "Lima Metropolitana",
            "moneda": "S/",
            "unidad": "galón",
            "fuente": "Respaldo local Andes Motor",
            "items": [dict(item) for item in _PRECIOS_COMBUSTIBLE_LIMA],
        }


class _IPv4SMTP(smtplib.SMTP):
    """SMTP forzado a IPv4 manteniendo el hostname para verificación TLS."""

    def _get_socket(self, host, port, timeout):
        addr = socket.getaddrinfo(host, port, socket.AF_INET, socket.SOCK_STREAM)[0][4]
        return socket.create_connection(addr, timeout, self.source_address)


class _IPv4SMTP_SSL(smtplib.SMTP_SSL):
    """SMTP_SSL forzado a IPv4 manteniendo el hostname para verificación TLS."""

    def _get_socket(self, host, port, timeout):
        addr = socket.getaddrinfo(host, port, socket.AF_INET, socket.SOCK_STREAM)[0][4]
        sock = socket.create_connection(addr, timeout, self.source_address)
        return self.context.wrap_socket(sock, server_hostname=self._host)


def _build_html_email(detalle: str) -> str:
    """Genera el cuerpo HTML estilizado para las confirmaciones de Andes Motor."""
    escaped_body = html.escape(detalle).replace("\n", "<br>")
    return (
        "<html><body style='font-family:Arial,sans-serif;background:#FAFAF9;padding:24px;color:#1C1917;'>"
        "<div style='max-width:560px;margin:0 auto;background:#FFFFFF;border:1px solid #E7E5E4;border-radius:12px;overflow:hidden;'>"
        "<div style='background:#EA580C;color:#FFFFFF;padding:16px 24px;font-weight:bold;font-size:18px;'>Andes Motor — Confirmación de Taller</div>"
        f"<div style='padding:24px;font-size:14px;line-height:1.6;'>{escaped_body}</div>"
        "<div style='padding:12px 24px;background:#F5F5F4;font-size:12px;color:#78716C;'>Av. Industrial 1450, Ate, Lima · Andes Motor</div>"
        "</div></body></html>"
    )


def _post_json(url: str, payload: dict, headers: dict | None = None, timeout: int = 12) -> str:
    """Envía un POST JSON por HTTPS (puerto 443) usando urllib."""
    req_headers = {"Content-Type": "application/json", "Accept": "application/json"}
    if headers:
        req_headers.update(headers)
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers=req_headers,
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", errors="ignore")


def enviar_correo_confirmacion(destinatario: str, asunto: str, detalle: str) -> str:
    """
    Envía un correo electrónico de confirmación al cliente.
    Soporta transporte HTTPS por puerto 443 (EMAIL_WEBHOOK_URL, BREVO_API_KEY, RESEND_API_KEY)
    compatible con Render Free, y SMTP clásico IPv4 (587 / 465) para ejecución local.

    Args:
        destinatario: Correo electrónico del cliente.
        asunto: Asunto del mensaje de confirmación.
        detalle: Cuerpo con el resumen de la cita o mantenimiento.
    """
    dest = (destinatario or "").strip()
    if not dest or "@" not in dest:
        return "No se pudo enviar el correo: dirección de correo inválida."

    html_body = _build_html_email(detalle)

    # 1. Transporte HTTPS vía Google Apps Script Web App (ideal para Render Free)
    if EMAIL_WEBHOOK_URL:
        try:
            _post_json(
                EMAIL_WEBHOOK_URL,
                {"to": dest, "subject": asunto, "text": detalle, "html": html_body},
            )
            logger.info("Correo enviado vía EMAIL_WEBHOOK_URL a %s", dest)
            return f"Correo de confirmación enviado exitosamente a {dest}."
        except Exception as exc:
            logger.warning("Error enviando vía EMAIL_WEBHOOK_URL a %s: %s", dest, exc)
            if not (SMTP_HOST and SMTP_USER and SMTP_PASSWORD):
                return (
                    f"La cita quedó registrada, pero falló el envío por webhook de correo a {dest} ({exc})."
                )

    # 2. Transporte HTTPS vía Brevo API (puerto 443)
    if BREVO_API_KEY and SMTP_USER:
        try:
            _post_json(
                "https://api.brevo.com/v3/smtp/email",
                {
                    "sender": {"name": "Andes Motor", "email": SMTP_USER},
                    "to": [{"email": dest}],
                    "subject": asunto,
                    "htmlContent": html_body,
                    "textContent": detalle,
                },
                headers={"api-key": BREVO_API_KEY},
            )
            logger.info("Correo enviado vía Brevo API a %s", dest)
            return f"Correo de confirmación enviado exitosamente a {dest}."
        except Exception as exc:
            logger.warning("Error enviando vía Brevo API a %s: %s", dest, exc)

    # 3. Transporte HTTPS vía Resend API (puerto 443)
    if RESEND_API_KEY:
        try:
            sender = f"Andes Motor <{SMTP_USER}>" if SMTP_USER else "Andes Motor <onboarding@resend.dev>"
            _post_json(
                "https://api.resend.com/emails",
                {
                    "from": sender,
                    "to": [dest],
                    "subject": asunto,
                    "html": html_body,
                    "text": detalle,
                },
                headers={"Authorization": f"Bearer {RESEND_API_KEY}"},
            )
            logger.info("Correo enviado vía Resend API a %s", dest)
            return f"Correo de confirmación enviado exitosamente a {dest}."
        except Exception as exc:
            logger.warning("Error enviando vía Resend API a %s: %s", dest, exc)

    if not (SMTP_HOST and SMTP_USER and SMTP_PASSWORD):
        logger.info(
            "[CORREO SIMULADO] Para=%s | Asunto=%s | Detalle=%s",
            dest,
            asunto,
            detalle,
        )
        print(f"[CORREO SIMULADO] Para: {dest} | Asunto: {asunto}\n{detalle}")
        return (
            f"Confirmación registrada en modo simulado para {dest} "
            "(configura EMAIL_WEBHOOK_URL o credenciales SMTP en .env)."
        )

    # 4. SMTP clásico forzado a IPv4 (con respaldo automático 587 <-> 465)
    msg = EmailMessage()
    msg["Subject"] = asunto
    msg["From"] = f"Andes Motor <{SMTP_USER}>"
    msg["To"] = dest
    msg.set_content(detalle, subtype="plain", charset="utf-8")
    msg.add_alternative(html_body, subtype="html", charset="utf-8")

    ports_to_try = [SMTP_PORT, 465] if SMTP_PORT != 465 else [465, 587]
    last_exc: Exception | None = None
    for port in ports_to_try:
        try:
            if port == 465:
                with _IPv4SMTP_SSL(SMTP_HOST, port, timeout=10) as server:
                    server.login(SMTP_USER, SMTP_PASSWORD)
                    server.send_message(msg)
            else:
                with _IPv4SMTP(SMTP_HOST, port, timeout=10) as server:
                    server.starttls()
                    server.login(SMTP_USER, SMTP_PASSWORD)
                    server.send_message(msg)
            logger.info("Correo de confirmación enviado por SMTP:%s a %s", port, dest)
            return f"Correo de confirmación enviado exitosamente a {dest}."
        except Exception as exc:
            last_exc = exc
            logger.warning("Error SMTP:%s enviando a %s: %s", port, dest, exc)

    return (
        f"La cita quedó registrada, pero el servidor bloqueó la conexión SMTP hacia {dest} "
        f"({last_exc}). Configura EMAIL_WEBHOOK_URL en Render para enviar correos por HTTPS."
    )


def consultar_mantenimiento(placa: str) -> str:
    """
    Consulta el historial de mantenimientos, estado actual y citas próximas de cualquier vehículo
    registrado en SQLite por su placa (o lista todos si placa='todos').

    Args:
        placa: Número de placa del vehículo (por ejemplo, 'ABC-123' o 'B7X-914'), o 'todos' para listar los registros recientes.
    """
    placa_norm = (placa or "").strip().upper()
    if not placa_norm:
        return "Por favor proporciona una placa válida para consultar (ej. ABC-123)."

    if placa_norm in {"TODOS", "TODAS", "ALL", "*"}:
        registros = listar_todos(limite=20)
        if not registros:
            return "No hay vehículos registrados actualmente en la base de datos del taller."
        lineas = ["Vehículos registrados en el taller:"]
        for reg in registros:
            lineas.append(
                f"- Placa {reg['placa']} ({reg['vehiculo']}) | Servicio: {reg['servicio']} | "
                f"Km: {reg['kilometraje']} | Fecha cita: {reg['fecha_cita']} | Estado: {reg['estado']}"
            )
        return "\n".join(lineas)

    registros = buscar_por_placa(placa_norm)
    if not registros:
        return (
            f"No se encontraron registros ni citas agendadas para la placa {placa_norm} "
            "en la base de datos del taller."
        )

    lineas = [f"Historial encontrado para la placa {registros[0]['placa']}:"]
    for reg in registros:
        lineas.append(
            f"- ID #{reg['id']} | Placa: {reg['placa']} | Vehículo: {reg['vehiculo']} | "
            f"Servicio: {reg['servicio']} | Km: {reg['kilometraje']} | "
            f"Fecha cita: {reg['fecha_cita']} | Estado: {reg['estado']} | Cliente: {reg['cliente']}"
        )
        if reg["observaciones"]:
            lineas.append(f"  Observaciones: {reg['observaciones']}")
    return "\n".join(lineas)


def registrar_mantenimiento(
    placa: str,
    cliente: str,
    email: str,
    servicio: str,
    fecha_cita: str,
    kilometraje: int = -1,
    vehiculo: str = "",
) -> str:
    """
    Registra una nueva cita o mantenimiento vehicular en la base de datos SQLite y envía
    automáticamente un correo electrónico de confirmación al cliente.

    Args:
        placa: Placa del vehículo (ej. 'XYZ-789'). Obligatorio.
        cliente: Nombre completo del cliente. Obligatorio.
        email: Correo electrónico del cliente para enviar la confirmación. Obligatorio.
        servicio: Descripción del servicio solicitado (ej. 'Cambio de aceite'). Obligatorio.
        fecha_cita: Fecha y hora deseada para la cita (ej. '2026-12-05 10:00'). Obligatorio.
        kilometraje: Kilometraje actual del vehículo indicado por el cliente (entero >= 0). Obligatorio: no inventar ni usar 0 si el cliente no lo dijo.
        vehiculo: Marca y modelo del vehículo (ej. 'Toyota Corolla 1.8'). Obligatorio: no usar 'No especificado' si el cliente no lo dijo.
    """
    faltantes = []
    if not (placa or "").strip():
        faltantes.append("placa")
    vehiculo_clean = (vehiculo or "").strip()
    if not vehiculo_clean or vehiculo_clean.lower() in {
        "no especificado",
        "no especificada",
        "desconocido",
        "n/a",
        "ninguno",
        "-",
    }:
        faltantes.append("marca y modelo del vehículo (ej. Toyota Corolla 1.8)")
    if not (cliente or "").strip():
        faltantes.append("nombre del cliente")
    if not (email or "").strip() or "@" not in email:
        faltantes.append("correo electrónico válido")
    if not (servicio or "").strip():
        faltantes.append("servicio requerido")
    if not (fecha_cita or "").strip():
        faltantes.append("fecha de la cita")
    try:
        km_num = int(kilometraje) if kilometraje is not None else -1
    except (TypeError, ValueError):
        km_num = -1
    if km_num < 0:
        faltantes.append("kilometraje actual del vehículo")

    if faltantes:
        return (
            "Faltan datos obligatorios para agendar la cita: "
            + ", ".join(faltantes)
            + ". Solicítalos al usuario antes de registrar."
        )

    reg = insertar_mantenimiento(
        placa=placa,
        cliente=cliente,
        email=email,
        servicio=servicio,
        fecha_cita=fecha_cita,
        kilometraje=km_num,
        vehiculo=vehiculo_clean,
        estado="Agendado",
    )

    detalle_correo = (
        f"Hola {reg['cliente']},\n\n"
        f"Tu cita en Andes Motor ha sido agendada correctamente:\n"
        f"- Código de registro: #{reg['id']}\n"
        f"- Placa: {reg['placa']}\n"
        f"- Vehículo: {reg['vehiculo']}\n"
        f"- Servicio: {reg['servicio']}\n"
        f"- Kilometraje: {reg['kilometraje']} km\n"
        f"- Fecha y hora: {reg['fecha_cita']}\n"
        f"- Estado: {reg['estado']}\n\n"
        "Dirección: Av. Industrial 1450, Ate, Lima.\n"
        "Gracias por confiar en Andes Motor."
    )
    estado_correo = enviar_correo_confirmacion(
        destinatario=reg["email"],
        asunto=f"Confirmación de cita #{reg['id']} - Andes Motor ({reg['placa']})",
        detalle=detalle_correo,
    )

    return (
        f"Cita #{reg['id']} agendada correctamente para la placa {reg['placa']} "
        f"({reg['servicio']}) el {reg['fecha_cita']}. {estado_correo}"
    )


def reprogramar_o_actualizar_mantenimiento(
    placa: str,
    nueva_fecha: str = "",
    nuevo_estado: str = "",
    observaciones: str = "",
    registro_id: int = 0,
) -> str:
    """
    Reprograma la fecha de una cita ya registrada o actualiza su estado (por ejemplo, de 'Agendado'
    a 'Cancelado', 'En proceso', 'Inspección final' o 'Completado') en SQLite y envía
    automáticamente un correo electrónico notificando el cambio al cliente.

    Args:
        placa: Placa del vehículo cuya cita se va a reprogramar o actualizar (ej. 'ABC-123'). Obligatorio.
        nueva_fecha: Nueva fecha y hora para la cita (ej. '2026-12-08 15:00'). Opcional si solo cambia el estado.
        nuevo_estado: Nuevo estado ('Agendado', 'En proceso', 'Inspección final', 'Completado' o 'Cancelado'). Opcional si solo se reprograma la fecha.
        observaciones: Motivo de la reprogramación o notas adicionales (opcional).
        registro_id: ID de cita específico si el vehículo tiene varias citas (opcional; 0 toma la cita pendiente más reciente).
    """
    placa_norm = (placa or "").strip().upper()
    if not placa_norm and not registro_id:
        return "Por favor indica la placa del vehículo cuya cita deseas reprogramar o actualizar."

    target: dict | None = None
    if registro_id and int(registro_id) > 0:
        candidate = obtener_por_id(int(registro_id))
        if candidate and (
            not placa_norm
            or candidate["placa"].replace("-", "").upper() == placa_norm.replace("-", "").upper()
        ):
            target = candidate
    else:
        registros = buscar_por_placa(placa_norm)
        if registros:
            pendientes = [
                r for r in registros if r["estado"] not in ("Completado", "Cancelado")
            ]
            target = pendientes[0] if pendientes else registros[0]

    if not target:
        return (
            f"No se encontró ninguna cita o mantenimiento registrado para la placa {placa_norm}."
        )

    fecha_clean = (nueva_fecha or "").strip()
    estado_raw = (nuevo_estado or "").strip()
    obs_clean = (observaciones or "").strip()

    if not fecha_clean and not estado_raw and not obs_clean:
        return (
            f"Indica la nueva fecha/hora o el nuevo estado deseado para la cita #{target['id']} "
            f"de la placa {target['placa']} (estado actual: {target['estado']}, fecha actual: {target['fecha_cita']})."
        )

    estado_final: str | None = None
    if estado_raw:
        estado_final = _ESTADOS_MAP.get(estado_raw.lower())
        if not estado_final:
            return (
                f"Estado '{estado_raw}' no válido. Los estados permitidos son: "
                + ", ".join(ESTADOS_VALIDOS)
                + "."
            )
    elif fecha_clean and target["estado"] == "Cancelado":
        estado_final = "Agendado"

    updated = actualizar_mantenimiento(
        registro_id=target["id"],
        nueva_fecha=fecha_clean or None,
        nuevo_estado=estado_final,
        observaciones=obs_clean or None,
    )
    if not updated:
        return f"No se pudo actualizar el registro #{target['id']}."

    cambios: list[str] = []
    if fecha_clean and fecha_clean != target["fecha_cita"]:
        cambios.append(f"Fecha reprogramada: {target['fecha_cita']} -> {updated['fecha_cita']}")
    if estado_final and estado_final != target["estado"]:
        cambios.append(f"Estado actualizado: {target['estado']} -> {updated['estado']}")
    if obs_clean:
        cambios.append(f"Observaciones: {updated['observaciones']}")
    resumen_cambios = "\n".join(f"- {c}" for c in cambios) if cambios else "- Registro actualizado"

    detalle_correo = (
        f"Hola {updated['cliente']},\n\n"
        f"Te confirmamos una actualización en tu mantenimiento/cita en Andes Motor:\n"
        f"- Código de registro: #{updated['id']}\n"
        f"- Placa: {updated['placa']}\n"
        f"- Vehículo: {updated['vehiculo']}\n"
        f"- Servicio: {updated['servicio']}\n"
        f"- Fecha de cita vigente: {updated['fecha_cita']}\n"
        f"- Estado actual: {updated['estado']}\n\n"
        f"Detalle del cambio:\n{resumen_cambios}\n\n"
        "Dirección: Av. Industrial 1450, Ate, Lima.\n"
        "Gracias por confiar en Andes Motor."
    )
    estado_correo = enviar_correo_confirmacion(
        destinatario=updated["email"],
        asunto=f"Actualización de cita #{updated['id']} - Andes Motor ({updated['placa']})",
        detalle=detalle_correo,
    )

    return (
        f"Cita #{updated['id']} ({updated['placa']}) actualizada correctamente: "
        f"fecha={updated['fecha_cita']}, estado={updated['estado']}. {estado_correo}"
    )


def consultar_precios_combustible(tipo_combustible: str = "todos") -> str:
    """
    Consulta los precios referenciales actualizados del combustible en Lima Metropolitana (S/ por galón).

    Args:
        tipo_combustible: Tipo a consultar ('regular', 'premium', 'diesel' o 'todos').
    """
    try:
        data = obtener_precios_combustible_data()
        filtro = (tipo_combustible or "todos").strip().lower()
        items = data["items"]

        if filtro and filtro not in {"todos", "todo", "all"}:
            filtrados = [
                item
                for item in items
                if filtro in item["tipo"].lower() or filtro in item["detalle"].lower()
            ]
            if filtrados:
                items = filtrados

        lineas = [f"Precios referenciales de combustible en {data['ciudad']} (S/ por galón):"]
        for item in items:
            lineas.append(
                f"- {item['tipo']} ({item['detalle']}): {item['moneda']} {item['precio']:.2f} / {item['unidad']}"
            )
        return "\n".join(lineas)
    except Exception as exc:
        logger.warning("Error consultando precios de combustible: %s", exc)
        return (
            "Precios referenciales en Lima (S/ por galón): "
            "Gasolina Regular ~S/ 16.49, Gasolina Premium ~S/ 18.90, Diésel B5 ~S/ 15.80."
        )


AGENT_TOOLS = [
    consultar_mantenimiento,
    registrar_mantenimiento,
    reprogramar_o_actualizar_mantenimiento,
    consultar_precios_combustible,
    enviar_correo_confirmacion,
]
