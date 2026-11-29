"""Lectura de solo consulta en el PostGIS de las capas (servicio `postgis`, ADR-0015).

Django no usa GeoDjango: el análisis lo calcula QGIS (scripts/analisis_rn11_qgis.py) y lo guarda en PostGIS; acá solo
se leen sus tablas. Si la base no responde o el análisis no corrió, `consultar` devuelve None y la
pantalla muestra su estado vacío.
"""

import logging

import psycopg
from django.conf import settings
from psycopg.rows import dict_row

logger = logging.getLogger(__name__)

# Corta una consulta que tarde demasiado (por ejemplo, un cruce espacial sobre una capa grande).
OPCIONES = "-c statement_timeout=15000"


def _leer(consultas: list[tuple]) -> list[list[dict]] | None:
    conexion = settings.POSTGIS
    if not conexion:
        return None
    try:
        with psycopg.connect(**conexion, connect_timeout=3, options=OPCIONES, row_factory=dict_row) as base:
            base.read_only = True
            return [base.execute(sql, parametros).fetchall() for sql, parametros in consultas]
    except psycopg.Error as error:
        logger.warning("PostGIS no disponible para la consulta: %s", error)
        return None


def consultar(*consultas: str) -> list[list[dict]] | None:
    """Ejecuta las consultas en una sola conexión y devuelve las filas de cada una."""
    return _leer([(sql, None) for sql in consultas])


def consultar_con_parametros(consulta, parametros) -> list[dict] | None:
    """Una consulta con parámetros (acepta `psycopg.sql`): nunca interpolar texto del usuario."""
    filas = _leer([(consulta, parametros)])
    return None if filas is None else filas[0]
