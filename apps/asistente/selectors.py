"""Lecturas de las capas en PostGIS para las herramientas del asistente.

El texto del usuario viaja siempre como parámetro; los nombres de tabla salen del catálogo de
capas y se citan con `psycopg.sql.Identifier`.
"""

import unicodedata

from psycopg import sql

from apps.administracion.postgis import consultar_con_parametros

# Comparación sin tildes ni mayúsculas, sin depender de la extensión unaccent.
CON_TILDE = "áéíóúüñ"
SIN_TILDE = "aeiouun"

SQL_LOCALIDADES = """
SELECT nombre, tipo, provincia, departamen AS departamento, canthab AS habitantes,
       ST_X(ST_PointOnSurface(geom)) AS lon, ST_Y(ST_PointOnSurface(geom)) AS lat
FROM public.localidades
WHERE translate(lower(nombre), %(con)s, %(sin)s) LIKE %(patron)s
ORDER BY (translate(lower(provincia), %(con)s, %(sin)s) = %(provincia)s) DESC,
         (translate(lower(nombre), %(con)s, %(sin)s) = %(exacto)s) DESC,
         canthab DESC NULLS LAST
LIMIT 5
"""

SQL_COLUMNAS = """
SELECT column_name AS columna FROM information_schema.columns
WHERE table_schema = 'public' AND table_name = %(tabla)s
"""


def normalizar(texto: str) -> str:
    sin_marcas = unicodedata.normalize("NFD", texto.lower())
    return "".join(letra for letra in sin_marcas if not unicodedata.combining(letra)).strip()


def _patron(texto: str) -> str:
    escapado = normalizar(texto).replace("\\", "\\\\").replace("%", r"\%").replace("_", r"\_")
    return f"%{escapado}%"


def _parametros_de_nombre(texto: str) -> dict:
    return {"con": CON_TILDE, "sin": SIN_TILDE, "patron": _patron(texto), "exacto": normalizar(texto)}


def buscar_localidades(nombre: str, provincia: str) -> list[dict] | None:
    parametros = {**_parametros_de_nombre(nombre), "provincia": normalizar(provincia)}
    return consultar_con_parametros(SQL_LOCALIDADES, parametros)


def columnas_de_capa(tabla: str) -> set[str] | None:
    filas = consultar_con_parametros(SQL_COLUMNAS, {"tabla": tabla})
    return None if filas is None else {fila["columna"] for fila in filas}


def buscar_elementos(tabla: str, nombre: str, en_chaco: bool, limite: int) -> list[dict] | None:
    """Cada fila trae sus atributos, un punto representativo y el total de coincidencias."""
    filtros = [sql.SQL("TRUE")]
    if nombre:
        filtros.append(sql.SQL("translate(lower(t.nombre), %(con)s, %(sin)s) LIKE %(patron)s"))
    if en_chaco:
        filtros.append(
            sql.SQL(
                "EXISTS (SELECT 1 FROM public.provincias p "
                "WHERE p.provincia = 'Chaco' AND ST_Intersects(p.geom, t.geom))"
            )
        )
    consulta = sql.SQL(
        "SELECT to_jsonb(t) - 'geom' AS atributos, count(*) OVER () AS total, "
        "ST_X(ST_PointOnSurface(t.geom)) AS lon, ST_Y(ST_PointOnSurface(t.geom)) AS lat "
        "FROM {tabla} t WHERE {filtros} ORDER BY t.gid LIMIT %(limite)s"
    ).format(tabla=sql.Identifier("public", tabla), filtros=sql.SQL(" AND ").join(filtros))
    return consultar_con_parametros(consulta, {**_parametros_de_nombre(nombre), "limite": limite})
