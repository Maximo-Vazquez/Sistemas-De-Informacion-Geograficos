"""Análisis espaciales de solo lectura sobre las capas del IGN en PostGIS.

Distancias, áreas de influencia y largos se miden en POSGAR 2007 faja 5 (EPSG:5347), como el
análisis de la RN 11 (ADR-0017). El `origen` es una geometría en EPSG:4326 (EWKT o hexadecimal).
Los nombres de tabla salen del catálogo de capas y se citan con `psycopg.sql.Identifier`; todo lo
demás viaja como parámetro.
"""

from dataclasses import dataclass

from psycopg import sql

from apps.administracion.postgis import consultar_con_parametros

from .selectors import _parametros_de_nombre

# Elementos que se dibujan como máximo en el mapa.
LIMITE_DIBUJO = 300

CHACO = "(SELECT ST_Union(geom) FROM public.provincias WHERE provincia = 'Chaco')"
METRICO = "ST_Transform(%(origen)s::geometry, 5347)"

# El texto buscado puede estar en el nombre o en el tipo (por ejemplo, "comisaría").
CON_TEXTO = (
    "translate(lower(concat_ws(' ', to_jsonb(t)->>'nombre', to_jsonb(t)->>'tipo')), %(con)s, %(sin)s) "
    "LIKE %(patron)s"
)


@dataclass(frozen=True)
class Filtro:
    solo_chaco: bool = True
    texto: str = ""


SQL_TIPO = """
SELECT type AS tipo FROM geometry_columns WHERE f_table_schema = 'public' AND f_table_name = %(tabla)s
"""

# La traza de una ruta es la unión de sus tramos recortados al Chaco.
SQL_RUTA = f"""
SELECT ST_Union(ST_Intersection(r.geom, c.geom))::text AS geometria
FROM public.red_vial r, (SELECT {CHACO} AS geom) c
WHERE r.nro_ruta = %(numero)s AND r.administra = %(administra)s AND ST_Intersects(r.geom, c.geom)
"""

SQL_AREA = f"""
SELECT ST_AsGeoJSON(ST_Transform(ST_SimplifyPreserveTopology(
           CASE WHEN %(solo_chaco)s
                THEN ST_Intersection(ST_Buffer({METRICO}, %(radio)s), ST_Transform({CHACO}, 5347))
                ELSE ST_Buffer({METRICO}, %(radio)s) END, 50), 4326), 5) AS area,
       ST_AsGeoJSON(ST_Simplify(%(origen)s::geometry, 0.0002), 5) AS origen
"""


def _en_chaco(tabla: str, solo_chaco: bool) -> sql.Composable:
    if not solo_chaco:
        return sql.SQL("TRUE")
    # En localidades manda el atributo: sobre el Bermejo, un punto de Formosa cae en el polígono.
    if tabla == "localidades":
        return sql.SQL("t.provincia = 'Chaco'")
    return sql.SQL(f"ST_Intersects(t.geom, {CHACO})")


def _condicion(tabla: str, filtro: Filtro) -> sql.Composable:
    partes = [_en_chaco(tabla, filtro.solo_chaco)]
    if filtro.texto:
        partes.append(sql.SQL(CON_TEXTO))
    return sql.SQL(" AND ").join(partes)


def _componer(consulta: str, tabla: str, **partes) -> sql.Composed:
    return sql.SQL(consulta).format(tabla=sql.Identifier("public", tabla), **partes)


def tipo_de_capa(tabla: str) -> str | None:
    """'POINT', 'LINE', 'POLYGON' u 'OTRO'; cadena vacía si no es una capa; None si la base no responde."""
    filas = consultar_con_parametros(SQL_TIPO, {"tabla": tabla})
    if filas is None:
        return None
    if not filas:
        return ""
    tipo = filas[0]["tipo"]
    return next((clave for clave in ("POINT", "LINE", "POLYGON") if clave in tipo), "OTRO")


def traza_de_ruta(numero: str, administra: str) -> str | None:
    """Geometría de la ruta en el Chaco; cadena vacía si no pasa por la provincia."""
    filas = consultar_con_parametros(SQL_RUTA, {"numero": numero, "administra": administra})
    return None if filas is None else (filas[0]["geometria"] or "")


def area_de_influencia(origen: str, radio: float, solo_chaco: bool) -> dict | None:
    filas = consultar_con_parametros(SQL_AREA, {"origen": origen, "radio": radio, "solo_chaco": solo_chaco})
    return None if filas is None else filas[0]


def elementos_en_radio(tabla: str, origen: str, radio: float, filtro: Filtro) -> list[dict] | None:
    """Los más próximos primero; cada fila repite el total y la población (si la capa la tiene)."""
    consulta = _componer(
        f"""
        WITH dentro AS (
            SELECT t.geom, to_jsonb(t) - 'geom' AS atributos,
                   ST_Distance(ST_Transform(t.geom, 5347), {METRICO}) AS metros
            FROM {{tabla}} t
            WHERE t.geom && ST_Transform(ST_Expand({METRICO}, %(radio)s * 1.1), 4326)
              AND ST_DWithin(ST_Transform(t.geom, 5347), {METRICO}, %(radio)s) AND {{condicion}}
        )
        SELECT atributos, metros, count(*) OVER () AS total,
               sum((atributos->>'canthab')::bigint) OVER () AS habitantes,
               count(*) FILTER (WHERE (atributos->>'canthab')::bigint > 0) OVER () AS con_dato,
               ST_AsGeoJSON(ST_Simplify(
                   ST_Intersection(geom, ST_Transform(ST_Buffer({METRICO}, %(radio)s), 4326)), 0.001, true), 4)
                   AS geojson
        FROM dentro ORDER BY metros LIMIT %(limite)s
        """,
        tabla,
        condicion=_condicion(tabla, filtro),
    )
    parametros = {**_parametros_de_nombre(filtro.texto), "origen": origen, "radio": radio, "limite": LIMITE_DIBUJO}
    return consultar_con_parametros(consulta, parametros)


def elementos_mas_cercanos(tabla: str, origen: str, filtro: Filtro, minimo: float, limite: int) -> list[dict] | None:
    """`minimo` en metros descarta el propio origen cuando se busca en su misma capa."""
    consulta = _componer(
        f"""
        WITH candidatos AS (
            SELECT t.geom, to_jsonb(t) - 'geom' AS atributos FROM {{tabla}} t
            WHERE {{condicion}} AND ST_Distance(ST_Transform(t.geom, 5347), {METRICO}) >= %(minimo)s
            ORDER BY t.geom <-> %(origen)s::geometry LIMIT 200
        )
        SELECT atributos, ST_Distance(ST_Transform(geom, 5347), {METRICO}) AS metros,
               ST_AsGeoJSON(ST_Simplify(geom, 0.0003, true), 5) AS geojson,
               ST_AsGeoJSON(ST_Transform(ST_ShortestLine({METRICO}, ST_Transform(geom, 5347)), 4326), 5)
                   AS conexion
        FROM candidatos ORDER BY metros LIMIT %(limite)s
        """,
        tabla,
        condicion=_condicion(tabla, filtro),
    )
    parametros = {**_parametros_de_nombre(filtro.texto), "origen": origen, "minimo": minimo, "limite": limite}
    return consultar_con_parametros(consulta, parametros)


def cruces_con_ruta(tabla: str, origen: str, numero: str, administra: str) -> list[dict] | None:
    """Un punto por cada lugar donde la capa corta la ruta (cortes a menos de 100 m cuentan como uno)."""
    # En la propia red vial no se cuentan los tramos de la misma ruta.
    otra_ruta = (
        sql.SQL("NOT (coalesce(t.nro_ruta, '') = %(numero)s AND coalesce(t.administra, '') = %(administra)s)")
        if tabla == "red_vial"
        else sql.SQL("TRUE")
    )
    consulta = _componer(
        """
        WITH cortes AS (
            SELECT t.gid, to_jsonb(t) - 'geom' AS atributos,
                   ST_PointOnSurface((ST_Dump(ST_Intersection(t.geom, %(origen)s::geometry))).geom) AS punto
            FROM {tabla} t
            WHERE ST_Intersects(t.geom, %(origen)s::geometry) AND {otra_ruta}
        ), agrupados AS (
            SELECT *, ST_ClusterDBSCAN(ST_Transform(punto, 5347), 100, 1)
                          OVER (PARTITION BY coalesce(atributos->>'nombre', '')) AS grupo
            FROM cortes
        ), unicos AS (
            SELECT DISTINCT ON (coalesce(atributos->>'nombre', ''), grupo) atributos, punto
            FROM agrupados ORDER BY coalesce(atributos->>'nombre', ''), grupo, gid
        )
        SELECT atributos, count(*) OVER () AS total, (SELECT count(DISTINCT gid) FROM cortes) AS elementos,
               ST_AsGeoJSON(punto, 5) AS geojson
        FROM unicos ORDER BY ST_Y(punto) DESC LIMIT %(limite)s
        """,
        tabla,
        otra_ruta=otra_ruta,
    )
    parametros = {"origen": origen, "numero": numero, "administra": administra, "limite": LIMITE_DIBUJO}
    return consultar_con_parametros(consulta, parametros)


def geojson_de(origen: str) -> str | None:
    """El origen simplificado, listo para dibujar."""
    consulta = "SELECT ST_AsGeoJSON(ST_Simplify(%(origen)s::geometry, 0.0002, true), 5) AS geojson"
    filas = consultar_con_parametros(consulta, {"origen": origen})
    return None if filas is None else filas[0]["geojson"]


def largo_de_traza(origen: str) -> dict | None:
    consulta = f"""
        SELECT ST_Length({METRICO}) / 1000 AS km,
               ST_AsGeoJSON(ST_Simplify(%(origen)s::geometry, 0.0002), 5) AS geojson
    """
    filas = consultar_con_parametros(consulta, {"origen": origen})
    return None if filas is None else filas[0]


def largo_en_chaco(tabla: str, nombre: str) -> list[dict] | None:
    """Kilómetros dentro del Chaco de una capa de líneas, agrupados por nombre."""
    filtro = (
        sql.SQL("translate(lower(to_jsonb(t)->>'nombre'), %(con)s, %(sin)s) LIKE %(patron)s")
        if nombre
        else sql.SQL("TRUE")
    )
    consulta = _componer(
        f"""
        WITH chaco AS MATERIALIZED (SELECT {CHACO} AS geom),
        tramos AS (
            SELECT coalesce(nullif(to_jsonb(t)->>'nombre', ''), 'Sin nombre') AS nombre,
                   CASE WHEN ST_CoveredBy(t.geom, c.geom) THEN t.geom
                        ELSE ST_Intersection(t.geom, c.geom) END AS geom
            FROM {{tabla}} t, chaco c WHERE ST_Intersects(t.geom, c.geom) AND {{filtro}}
        ), por_nombre AS (
            SELECT nombre, sum(ST_Length(ST_Transform(geom, 5347))) / 1000 AS km,
                   ST_Collect(geom) AS geom
            FROM tramos GROUP BY nombre
        )
        SELECT nombre, km, sum(km) OVER () AS total_km, count(*) OVER () AS nombres,
               ST_AsGeoJSON(ST_Simplify(geom, 0.001), 4) AS geojson
        FROM por_nombre ORDER BY km DESC LIMIT 15
        """,
        tabla,
        filtro=filtro,
    )
    return consultar_con_parametros(consulta, _parametros_de_nombre(nombre))
