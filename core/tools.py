"""Herramientas (Function Calling) para consulta de placas, citas, combustible y correo."""

from email.message import EmailMessage
import html
import logging
import smtplib

from core.config import SMTP_HOST, SMTP_PASSWORD, SMTP_PORT, SMTP_USER
from core.database import buscar_por_placa, insertar_mantenimiento

logger = logging.getLogger(__name__)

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


def enviar_correo_confirmacion(destinatario: str, asunto: str, detalle: str) -> str:
    """
    Envía un correo electrónico de confirmación al cliente usando SMTP configurado en .env.
    Si las credenciales SMTP no están definidas, registra el envío simulado en consola
    y devuelve confirmación sin lanzar error.

    Args:
        destinatario: Correo electrónico del cliente.
        asunto: Asunto del mensaje de confirmación.
        detalle: Cuerpo con el resumen de la cita o mantenimiento.
    """
    dest = (destinatario or "").strip()
    if not dest or "@" not in dest:
        return "No se pudo enviar el correo: dirección de correo inválida."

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
            "(configura SMTP_HOST, SMTP_USER y SMTP_PASSWORD en .env para envío real)."
        )

    msg = EmailMessage()
    msg["Subject"] = asunto
    msg["From"] = f"Andes Motor <{SMTP_USER}>"
    msg["To"] = dest
    msg.set_content(detalle, subtype="plain", charset="utf-8")

    escaped_body = html.escape(detalle).replace("\n", "<br>")
    html_body = (
        "<html><body style='font-family:Arial,sans-serif;background:#FAFAF9;padding:24px;color:#1C1917;'>"
        "<div style='max-width:560px;margin:0 auto;background:#FFFFFF;border:1px solid #E7E5E4;border-radius:12px;overflow:hidden;'>"
        "<div style='background:#EA580C;color:#FFFFFF;padding:16px 24px;font-weight:bold;font-size:18px;'>Andes Motor — Confirmación de Taller</div>"
        f"<div style='padding:24px;font-size:14px;line-height:1.6;'>{escaped_body}</div>"
        "<div style='padding:12px 24px;background:#F5F5F4;font-size:12px;color:#78716C;'>Av. Industrial 1450, Ate, Lima · Andes Motor</div>"
        "</div></body></html>"
    )
    msg.add_alternative(html_body, subtype="html", charset="utf-8")

    try:
        if SMTP_PORT == 465:
            with smtplib.SMTP_SSL(SMTP_HOST, SMTP_PORT, timeout=10) as server:
                server.login(SMTP_USER, SMTP_PASSWORD)
                server.send_message(msg)
        else:
            with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=10) as server:
                server.starttls()
                server.login(SMTP_USER, SMTP_PASSWORD)
                server.send_message(msg)
        logger.info("Correo de confirmación enviado a %s", dest)
        return f"Correo de confirmación enviado exitosamente a {dest}."
    except Exception as exc:
        logger.warning("Error SMTP enviando a %s: %s", dest, exc)
        return (
            f"La cita quedó registrada, pero no se pudo enviar el correo real a {dest} "
            f"por un error de conexión SMTP ({exc})."
        )


def consultar_mantenimiento(placa: str) -> str:
    """
    Consulta el historial de mantenimientos y citas próximas de un vehículo en SQLite por su placa.

    Args:
        placa: Número de placa del vehículo (por ejemplo, 'ABC-123' o 'B7X-914').
    """
    placa_norm = (placa or "").strip().upper()
    if not placa_norm:
        return "Por favor proporciona una placa válida para consultar (ej. ABC-123)."

    registros = buscar_por_placa(placa_norm)
    if not registros:
        return (
            f"No se encontraron registros ni citas agendadas para la placa {placa_norm} "
            "en la base de datos del taller."
        )

    lineas = [f"Historial encontrado para la placa {placa_norm}:"]
    for reg in registros:
        lineas.append(
            f"- ID #{reg['id']} | Vehículo: {reg['vehiculo']} | Servicio: {reg['servicio']} | "
            f"Km: {reg['kilometraje']} | Fecha cita: {reg['fecha_cita']} | "
            f"Estado: {reg['estado']} | Cliente: {reg['cliente']}"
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
    kilometraje: int = 0,
    vehiculo: str = "No especificado",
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
        kilometraje: Kilometraje actual aproximado del vehículo (opcional, por defecto 0).
        vehiculo: Marca y modelo del vehículo (opcional, por defecto 'No especificado').
    """
    faltantes = []
    if not (placa or "").strip():
        faltantes.append("placa")
    if not (cliente or "").strip():
        faltantes.append("nombre del cliente")
    if not (email or "").strip() or "@" not in email:
        faltantes.append("correo electrónico válido")
    if not (servicio or "").strip():
        faltantes.append("servicio requerido")
    if not (fecha_cita or "").strip():
        faltantes.append("fecha de la cita")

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
        kilometraje=kilometraje,
        vehiculo=vehiculo,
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
    consultar_precios_combustible,
    enviar_correo_confirmacion,
]
