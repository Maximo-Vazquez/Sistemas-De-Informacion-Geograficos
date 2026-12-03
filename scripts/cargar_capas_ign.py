"""Carga las capas del SIG IGN 250 en PostGIS y las publica en GeoServer (ADR-0010).

Requiere los servicios `postgis` y `geoserver` de docker-compose.yml en marcha. Usa la imagen
oficial de GDAL (ogr2ogr) dentro de la red de Compose, así que no hace falta instalar nada.

    python scripts/cargar_capas_ign.py              # carga y publica todas las capas
    python scripts/cargar_capas_ign.py --solo-publicar   # publica capas y estilos sin recargar
    python scripts/cargar_capas_ign.py --solo-estilos    # actualiza solo la cartografía publicada

También crea las capas editables del relevamiento propio, una por tipo de geometría (ADR-0022):
`elementos_relevados_punto`, `elementos_relevados_linea` y `elementos_relevados_poligono`. Si
encuentra la capa única anterior (`elementos_relevados`), pasa sus elementos a la capa de su tipo y
la quita. Aplica la simbología: las 47 capas del IGN con los SLD que genera
`scripts/simbologia_ign.py` (ADR-0014) y las editables con `geoserver/estilos/visor_<capa>.sld`.

Es idempotente: vuelve a crear cada tabla (-overwrite) y salta las capas ya publicadas.
"""

import argparse
import base64
import json
import os
import subprocess
import sys
import unicodedata
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

from simbologia_ign import ESTILOS as SIMBOLOGIA_IGN
from simbologia_ign import sld as generar_sld

RAIZ = Path(__file__).resolve().parent.parent
ZIP = RAIZ / "docs" / "tpi" / "sig_ign.zip"
CARPETA = RAIZ / "docs" / "tpi" / "sig_ign" / "SIG_IGN2011"
IMAGEN_GDAL = "ghcr.io/osgeo/gdal:ubuntu-small-3.11.3"

DB = os.environ.get("POSTGIS_DB", "sig_ign")
USUARIO = os.environ.get("POSTGIS_USER", "sig_ign")
CLAVE = os.environ.get("POSTGIS_PASSWORD", "sig_ign")
GEOSERVER = os.environ.get("GEOSERVER_URL", "http://localhost:8085/geoserver").rstrip("/")
ESPACIO = os.environ.get("GEOSERVER_WORKSPACE", "ign")
GS_USUARIO = os.environ.get("GEOSERVER_ADMIN_USER", "admin")
GS_CLAVE = os.environ.get("GEOSERVER_ADMIN_PASSWORD", "geoserver")
ALMACEN = "sig_ign"
ESTILOS = RAIZ / "geoserver" / "estilos"
# Relevamiento propio: una capa por tipo de geometría (ADR-0022). Tabla -> (tipo PostGIS, título).
EDITABLES = {
    "elementos_relevados_punto": ("Point", "Elementos relevados (puntos)"),
    "elementos_relevados_linea": ("LineString", "Elementos relevados (líneas)"),
    "elementos_relevados_poligono": ("Polygon", "Elementos relevados (polígonos)"),
}
# Capa única de antes de ADR-0022, con geometría genérica.
LEGADO = "elementos_relevados"


def sql_editables() -> str:
    tablas = "".join(
        f"""
CREATE TABLE IF NOT EXISTS {tabla} (
    gid serial PRIMARY KEY,
    nombre varchar(120) NOT NULL,
    categoria varchar(60),
    descripcion text,
    responsable varchar(120),
    fecha date DEFAULT current_date,
    geom geometry({tipo}, 4326) NOT NULL
);
CREATE INDEX IF NOT EXISTS {tabla}_geom_idx ON {tabla} USING gist (geom);
"""
        for tabla, (tipo, _titulo) in EDITABLES.items()
    )
    # Cada parte de un elemento de la capa anterior pasa a la tabla de su tipo; después se borra.
    pase = "".join(
        f"""
        INSERT INTO {tabla} (nombre, categoria, descripcion, responsable, fecha, geom)
        SELECT nombre, categoria, descripcion, responsable, fecha, parte.geom
        FROM {LEGADO}, ST_Dump({LEGADO}.geom) AS parte
        WHERE GeometryType(parte.geom) = '{tipo.upper()}';"""
        for tabla, (tipo, _titulo) in EDITABLES.items()
    )
    return f"""{tablas}
DO $$
BEGIN
    IF to_regclass('public.{LEGADO}') IS NOT NULL THEN{pase}
        DROP TABLE {LEGADO};
    END IF;
END $$;
"""


def nombre_tabla(archivo: Path) -> str:
    """'Líneas_de_Conducción_Ene' -> 'lineas_de_conduccion_ene'."""
    sin_acentos = unicodedata.normalize("NFKD", archivo.stem).encode("ascii", "ignore").decode()
    return sin_acentos.lower()


def extraer():
    if CARPETA.exists():
        return
    if not ZIP.exists():
        sys.exit(f"No está {ZIP}. Descargalo desde el enlace de la consigna (docs/tpi/practico.pdf).")
    print("Descomprimiendo sig_ign.zip…")
    with zipfile.ZipFile(ZIP) as archivo:
        archivo.extractall(ZIP.parent)


def red_compose() -> str:
    salida = subprocess.run(
        ["docker", "compose", "ps", "-q", "postgis"], cwd=RAIZ, capture_output=True, text=True, check=True
    ).stdout.strip()
    if not salida:
        sys.exit("PostGIS no está corriendo: docker compose up -d postgis geoserver")
    inspeccion = subprocess.run(
        ["docker", "inspect", "-f", "{{json .NetworkSettings.Networks}}", salida],
        capture_output=True, text=True, check=True,
    ).stdout
    return next(iter(json.loads(inspeccion)))


def cargar(capas: list[Path]):
    red = red_compose()
    conexion = f"PG:host=postgis dbname={DB} user={USUARIO} password={CLAVE}"
    for numero, shp in enumerate(capas, 1):
        tabla = nombre_tabla(shp)
        print(f"[{numero}/{len(capas)}] {shp.stem} -> {tabla}")
        subprocess.run(
            [
                "docker", "run", "--rm", "--network", red, "-v", f"{CARPETA}:/datos:ro", IMAGEN_GDAL,
                "ogr2ogr", "-f", "PostgreSQL", conexion, f"/datos/{shp.name}",
                "-nln", tabla, "-overwrite", "-progress",
                "-nlt", "PROMOTE_TO_MULTI", "-a_srs", "EPSG:4326",
                "-lco", "GEOMETRY_NAME=geom", "-lco", "FID=gid", "-lco", "SPATIAL_INDEX=GIST",
                "-lco", "PRECISION=NO",
                # Los .dbf del IGN están en Windows-1252 (ver registro 2026-10-29).
                "--config", "SHAPE_ENCODING", "CP1252",
            ],
            check=True,
        )


def crear_editables():
    subprocess.run(
        ["docker", "compose", "exec", "-T", "postgis", "psql", "-U", USUARIO, "-d", DB, "-v", "ON_ERROR_STOP=1"],
        cwd=RAIZ, input=sql_editables(), text=True, check=True, capture_output=True,
    )
    print(f"Capas editables listas: {', '.join(EDITABLES)}.")


def quitar_legado():
    """Despublica la capa única anterior a ADR-0022 y su estilo, si siguen en GeoServer."""
    ruta = f"workspaces/{ESPACIO}/datastores/{ALMACEN}/featuretypes/{LEGADO}"
    if geoserver("GET", ruta) == 200:
        print(f"Despublicada {ESPACIO}:{LEGADO} ({geoserver('DELETE', f'{ruta}?recurse=true')})")
    estilo = f"workspaces/{ESPACIO}/styles/visor_{LEGADO}"
    if geoserver("GET", f"{estilo}.json") == 200:
        geoserver("DELETE", f"{estilo}?purge=true")


def geoserver(metodo: str, ruta: str, cuerpo: dict | bytes | None = None, tipo: str = "application/json") -> int:
    credencial = base64.b64encode(f"{GS_USUARIO}:{GS_CLAVE}".encode()).decode()
    datos = json.dumps(cuerpo).encode() if isinstance(cuerpo, dict) else cuerpo
    pedido = urllib.request.Request(
        f"{GEOSERVER}/rest/{ruta}",
        method=metodo,
        data=datos,
        headers={"Authorization": f"Basic {credencial}", "Content-Type": tipo, "Accept": "application/json"},
    )
    try:
        with urllib.request.urlopen(pedido) as respuesta:
            return respuesta.status
    except urllib.error.HTTPError as error:
        return error.code


def publicar(capas: list[tuple[str, str]]):
    if geoserver("GET", f"workspaces/{ESPACIO}") == 404:
        geoserver("POST", "workspaces", {"workspace": {"name": ESPACIO}})
    if geoserver("GET", f"workspaces/{ESPACIO}/datastores/{ALMACEN}") == 404:
        parametros = {"host": "postgis", "port": "5432", "database": DB, "user": USUARIO,
                      "passwd": CLAVE, "dbtype": "postgis", "schema": "public"}
        estado = geoserver("POST", f"workspaces/{ESPACIO}/datastores", {
            "dataStore": {"name": ALMACEN, "connectionParameters": {"entry": [
                {"@key": clave, "$": valor} for clave, valor in parametros.items()
            ]}},
        })
        print(f"Almacén {ALMACEN}: {estado}")
    for tabla, titulo in capas:
        ruta = f"workspaces/{ESPACIO}/datastores/{ALMACEN}/featuretypes"
        if geoserver("GET", f"{ruta}/{tabla}") == 200:
            continue
        tipo = {"name": tabla, "nativeName": tabla, "title": titulo, "srs": "EPSG:4326"}
        estado = geoserver("POST", ruta, {"featureType": tipo})
        print(f"Publicada {ESPACIO}:{tabla} ({estado})")


def estilos() -> list[tuple[str, str, bytes]]:
    """(capa, estilo, SLD): las capas del IGN desde simbologia_ign.py y las editables desde sus archivos."""
    generados = [
        (capa, f"ign_{capa}", generar_sld(f"ign_{capa}", estilo).encode())
        for capa, estilo in SIMBOLOGIA_IGN.items()
    ]
    editables = [(tabla, f"visor_{tabla}", (ESTILOS / f"visor_{tabla}.sld").read_bytes()) for tabla in EDITABLES]
    return [*generados, *editables]


def publicar_estilo(capa, estilo, contenido):
    ruta = f"workspaces/{ESPACIO}/styles"
    estado = geoserver("GET", f"{ruta}/{estilo}.json")
    if estado == 404:
        metodo, destino = "POST", f"{ruta}?name={estilo}"
    elif estado == 200:
        metodo, destino = "PUT", f"{ruta}/{estilo}"
    else:
        sys.exit(f"No se pudo consultar {ESPACIO}:{estilo} (HTTP {estado}).")
    estado = geoserver(metodo, destino, contenido, "application/vnd.ogc.sld+xml")
    if estado not in (200, 201):
        sys.exit(f"No se pudo guardar {ESPACIO}:{estilo} (HTTP {estado}).")
    capa_gs = {"layer": {"defaultStyle": {"name": f"{ESPACIO}:{estilo}"}}}
    estado = geoserver("PUT", f"layers/{ESPACIO}:{capa}", capa_gs)
    if estado != 200:
        sys.exit(f"No se pudo asignar {estilo} a {ESPACIO}:{capa} (HTTP {estado}).")
    print(f"Estilo {estilo} -> {ESPACIO}:{capa}")


def publicar_estilos():
    for capa, estilo, contenido in estilos():
        publicar_estilo(capa, estilo, contenido)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    modo = parser.add_mutually_exclusive_group()
    modo.add_argument("--solo-publicar", action="store_true", help="no recarga PostGIS")
    modo.add_argument("--solo-estilos", action="store_true", help="actualiza los estilos de capas ya publicadas")
    args = parser.parse_args()
    if args.solo_estilos:
        publicar_estilos()
        return
    extraer()
    shapefiles = sorted(CARPETA.glob("*.shp"))
    if not args.solo_publicar:
        cargar(shapefiles)
    crear_editables()
    capas = [(nombre_tabla(shp), shp.stem.replace("_", " ")) for shp in shapefiles]
    publicar([*capas, *((tabla, titulo) for tabla, (_tipo, titulo) in EDITABLES.items())])
    quitar_legado()
    publicar_estilos()
    print(f"Listo: {len(capas)} capas del IGN y {len(EDITABLES)} editables en {ESPACIO}.")


if __name__ == "__main__":
    main()
