"""
Capa de acceso a datos.
Todas las páginas piden los datos a través de estas funciones, nunca leen
los ficheros directamente. Así la caché y el manejo de errores están en un único sitio.
"""
from __future__ import annotations  # permite "str | None" en Python 3.9

import sqlite3

import pandas as pd

from config import GPS_DB, PERFORMANCE_CSV
from utils.cache import cache


class DataError(Exception):
    """Error controlado al cargar datos: su mensaje se muestra al usuario."""


# ---------------------------------------------------------------------------
# Fuente 1: CSV de performance
# ---------------------------------------------------------------------------
@cache.memoize()
def cargar_performance() -> pd.DataFrame:
    """Lee el CSV de estadísticas de partido. Resultado cacheado."""
    if not PERFORMANCE_CSV.exists():
        raise DataError(
            "No se encuentra data/performance.csv. "
            "Ejecuta: python scripts/generar_datos.py"
        )
    try:
        df = pd.read_csv(PERFORMANCE_CSV, parse_dates=["fecha"])
    except Exception as e:  # CSV corrupto, mal formado, etc.
        raise DataError(f"Error leyendo performance.csv: {e}") from e

    if df.empty:
        raise DataError("performance.csv está vacío.")
    return df


# ---------------------------------------------------------------------------
# Fuente 2: base de datos SQLite de GPS
# ---------------------------------------------------------------------------
@cache.memoize()
def cargar_gps(fecha_inicio: str | None = None, fecha_fin: str | None = None) -> pd.DataFrame:
    """
    Consulta las sesiones GPS entre dos fechas (formato 'AAAA-MM-DD').
    El filtro de fechas se hace en SQL para traer solo lo necesario.
    Cada combinación de fechas se cachea por separado.
    """
    if not GPS_DB.exists():
        raise DataError(
            "No se encuentra data/gps.db. "
            "Ejecuta: python scripts/generar_datos.py"
        )

    consulta = "SELECT * FROM sesiones_gps WHERE 1=1"
    parametros = []
    if fecha_inicio:
        consulta += " AND fecha >= ?"
        parametros.append(fecha_inicio)
    if fecha_fin:
        consulta += " AND fecha <= ?"
        parametros.append(fecha_fin)
    consulta += " ORDER BY fecha"

    try:
        with sqlite3.connect(GPS_DB) as conn:
            df = pd.read_sql_query(consulta, conn, params=parametros)
    except sqlite3.Error as e:
        raise DataError(f"Error consultando gps.db: {e}") from e

    df["fecha"] = pd.to_datetime(df["fecha"])
    return df


# ---------------------------------------------------------------------------
# Utilidades para rellenar los filtros (dropdowns)
# ---------------------------------------------------------------------------
def lista_jugadores() -> list[str]:
    """Jugadores ordenados alfabéticamente (para los desplegables)."""
    return sorted(cargar_performance()["jugador"].unique())


def lista_posiciones() -> list[str]:
    """Posiciones disponibles."""
    return sorted(cargar_performance()["posicion"].unique())