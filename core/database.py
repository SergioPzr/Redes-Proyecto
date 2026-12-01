"""Base de datos SQLite para registro y consulta de mantenimientos vehiculares."""

import re
import sqlite3
from pathlib import Path

from core.config import DB_PATH

_INITIAL_RECORDS = [
    (
        "B7X-914",
        "Toyota Corolla 1.8",
        "Carlos Mendoza",
        "carlos.mendoza@example.com",
        "Pastillas y Rectificación de Frenos",
        68420,
        "2026-12-01 10:00",
        "En proceso",
        "Revisión de discos delanteros y líquido DOT 3.",
    ),
    (
        "V2M-482",
        "Hyundai Accent 1.6",
        "Lucía Paredes",
        "lucia.paredes@example.com",
        "Mantenimiento Preventivo 10k km",
        10150,
        "2026-12-01 14:30",
        "Inspección final",
        "Cambio de aceite 5W-30, rotación de llantas y prueba de batería.",
    ),
    (
        "ABC-123",
        "Nissan Versa 1.6",
        "Jorge Quispe",
        "jorge.quispe@example.com",
        "Cambio de Aceite Sintético 5W-30",
        45000,
        "2026-11-28 09:00",
        "Completado",
        "Incluye filtro original y revisión de niveles.",
    ),
    (
        "F9K-305",
        "Kia Rio 1.4",
        "Andrea Torres",
        "andrea.torres@example.com",
        "Revisión Técnica Pre-CITV",
        82900,
        "2026-11-26 11:00",
        "Completado",
        "Escaneo OBD-II sin códigos activos; frenos y luces conformes.",
    ),
]


def _get_connection(db_path: Path | None = None) -> sqlite3.Connection:
    """Abre una conexión SQLite con row_factory tipo diccionario."""
    target = Path(db_path) if db_path else DB_PATH
    target.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(target), timeout=10.0)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path: Path | None = None) -> None:
    """Crea la tabla mantenimientos e inserta los 4 registros iniciales si está vacía."""
    with _get_connection(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS mantenimientos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                placa TEXT NOT NULL,
                vehiculo TEXT,
                cliente TEXT NOT NULL,
                email TEXT NOT NULL,
                servicio TEXT NOT NULL,
                kilometraje INTEGER,
                fecha_cita TEXT NOT NULL,
                estado TEXT DEFAULT 'Agendado',
                observaciones TEXT,
                creado_en TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        row = conn.execute("SELECT COUNT(*) AS total FROM mantenimientos").fetchone()
        if row and row["total"] == 0:
            conn.executemany(
                """
                INSERT INTO mantenimientos (
                    placa, vehiculo, cliente, email, servicio,
                    kilometraje, fecha_cita, estado, observaciones
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                _INITIAL_RECORDS,
            )
        conn.commit()


def _row_to_dict(row: sqlite3.Row) -> dict:
    return {
        "id": row["id"],
        "placa": row["placa"],
        "vehiculo": row["vehiculo"] or "No especificado",
        "cliente": row["cliente"],
        "email": row["email"],
        "servicio": row["servicio"],
        "kilometraje": row["kilometraje"] if row["kilometraje"] is not None else 0,
        "fecha_cita": row["fecha_cita"],
        "estado": row["estado"] or "Agendado",
        "observaciones": row["observaciones"] or "",
        "creado_en": str(row["creado_en"]) if row["creado_en"] else "",
    }


def buscar_por_placa(placa: str, db_path: Path | None = None) -> list[dict]:
    """Busca registros de mantenimiento por placa ignorando guiones, espacios y mayúsculas."""
    init_db(db_path)
    placa_norm = re.sub(r"[\s-]+", "", (placa or "").strip().upper())
    if not placa_norm:
        return []
    with _get_connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT * FROM mantenimientos
            WHERE REPLACE(REPLACE(UPPER(TRIM(placa)), '-', ''), ' ', '') = ?
            ORDER BY id DESC
            """,
            (placa_norm,),
        ).fetchall()
    return [_row_to_dict(r) for r in rows]


def listar_todos(limite: int = 20, db_path: Path | None = None) -> list[dict]:
    """Lista los registros de mantenimiento más recientes hasta el límite indicado."""
    init_db(db_path)
    safe_limit = max(1, min(int(limite), 100))
    with _get_connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT * FROM mantenimientos
            ORDER BY id DESC
            LIMIT ?
            """,
            (safe_limit,),
        ).fetchall()
    return [_row_to_dict(r) for r in rows]


def obtener_por_id(registro_id: int, db_path: Path | None = None) -> dict | None:
    """Obtiene un registro de mantenimiento por su ID."""
    init_db(db_path)
    with _get_connection(db_path) as conn:
        row = conn.execute(
            "SELECT * FROM mantenimientos WHERE id = ?",
            (int(registro_id),),
        ).fetchone()
    return _row_to_dict(row) if row else None


def actualizar_mantenimiento(
    registro_id: int,
    nueva_fecha: str | None = None,
    nuevo_estado: str | None = None,
    nuevo_servicio: str | None = None,
    observaciones: str | None = None,
    db_path: Path | None = None,
) -> dict | None:
    """Actualiza fecha, estado, servicio u observaciones de un registro existente."""
    init_db(db_path)
    updates: list[str] = []
    params: list[object] = []

    if nueva_fecha is not None and nueva_fecha.strip():
        updates.append("fecha_cita = ?")
        params.append(nueva_fecha.strip())
    if nuevo_estado is not None and nuevo_estado.strip():
        updates.append("estado = ?")
        params.append(nuevo_estado.strip())
    if nuevo_servicio is not None and nuevo_servicio.strip():
        updates.append("servicio = ?")
        params.append(nuevo_servicio.strip())
    if observaciones is not None and observaciones.strip():
        updates.append("observaciones = ?")
        params.append(observaciones.strip())

    if not updates:
        return obtener_por_id(registro_id, db_path=db_path)

    params.append(int(registro_id))
    with _get_connection(db_path) as conn:
        cursor = conn.execute(
            f"UPDATE mantenimientos SET {', '.join(updates)} WHERE id = ?",
            tuple(params),
        )
        conn.commit()
        if cursor.rowcount == 0:
            return None
        row = conn.execute(
            "SELECT * FROM mantenimientos WHERE id = ?",
            (int(registro_id),),
        ).fetchone()
    return _row_to_dict(row) if row else None


def eliminar_mantenimiento(registro_id: int, db_path: Path | None = None) -> bool:
    """Elimina un registro de mantenimiento por su ID y sincroniza la secuencia."""
    init_db(db_path)
    with _get_connection(db_path) as conn:
        cursor = conn.execute(
            "DELETE FROM mantenimientos WHERE id = ?",
            (int(registro_id),),
        )
        if cursor.rowcount > 0:
            conn.execute(
                "UPDATE sqlite_sequence SET seq = COALESCE((SELECT MAX(id) FROM mantenimientos), 0) "
                "WHERE name = 'mantenimientos'"
            )
        conn.commit()
        return cursor.rowcount > 0


def insertar_mantenimiento(
    placa: str,
    cliente: str,
    email: str,
    servicio: str,
    fecha_cita: str,
    kilometraje: int = 0,
    vehiculo: str = "No especificado",
    estado: str = "Agendado",
    observaciones: str = "",
    db_path: Path | None = None,
) -> dict:
    """Inserta un nuevo mantenimiento o cita en SQLite y devuelve el registro creado."""
    init_db(db_path)
    placa_norm = placa.strip().upper()
    km_val = int(kilometraje) if kilometraje is not None else 0

    with _get_connection(db_path) as conn:
        cursor = conn.execute(
            """
            INSERT INTO mantenimientos (
                placa, vehiculo, cliente, email, servicio,
                kilometraje, fecha_cita, estado, observaciones
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                placa_norm,
                (vehiculo or "No especificado").strip(),
                cliente.strip(),
                email.strip(),
                servicio.strip(),
                km_val,
                fecha_cita.strip(),
                (estado or "Agendado").strip(),
                (observaciones or "").strip(),
            ),
        )
        new_id = cursor.lastrowid
        conn.commit()
        row = conn.execute(
            "SELECT * FROM mantenimientos WHERE id = ?",
            (new_id,),
        ).fetchone()
    return _row_to_dict(row)
