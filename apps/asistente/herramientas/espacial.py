"""Piezas comunes de las herramientas espaciales: origen del análisis, capas y dibujo en el mapa."""

import json
import re
from dataclasses import dataclass

from .. import selectors, selectors_espaciales
from ..pedido import Pedido
from .base import NoSePuede

ELEMENTOS_CON_ETIQUETA = 15
# Nombres que no distinguen un elemento de otro: no se rotulan en el mapa.
NOMBRES_GENERICOS = {"sin nombre", "elemento sin nombre", "arroyo", "directriz"}
SIN_BASE = "La base de datos de capas no responde o la consulta tardó demasiado."

RUTA = {"type": "string", "description": "Ruta como 'RN 16' (nacional) o 'RP 90' (provincial)."}

# Parámetros para indicar desde dónde se analiza: una ruta o una localidad.
ORIGEN = {
    "ruta": {**RUTA, "description": f"{RUTA['description']} Se usa su traza en el Chaco. No combinar con lugar."},
    "lugar": {"type": "string", "description": "Nombre de una localidad. No combinar con ruta."},
    "provincia": {"type": "string", "description": "Provincia de la localidad. Por defecto, Chaco."},
}


@dataclass(frozen=True)
class Origen:
    # Geometría en EPSG:4326 (EWKT o hexadecimal) que entiende PostGIS.
    geometria: str
    descripcion: str
    en_chaco: bool
    es_lugar: bool


def exigir(resultado):
    if resultado is None:
        raise NoSePuede(SIN_BASE)
    return resultado


def validar_capa(capa: str, pedido: Pedido, tipos: tuple[str, ...] = ()) -> str:
    """Devuelve el tipo de geometría de una capa del catálogo; `tipos` limita las admitidas."""
    if capa not in pedido.capas:
        raise NoSePuede(f"La capa {capa} no está en el catálogo.")
    tipo = exigir(selectors_espaciales.tipo_de_capa(capa))
    if not tipo:
        raise NoSePuede(f"La capa {capa} no se puede analizar: para la RN 11 usá analisis_rn11.")
    if tipos and tipo not in tipos:
        raise NoSePuede(f"La capa {capa} no tiene el tipo de geometría que necesita esta operación.")
    return tipo


def leer_ruta(texto) -> tuple[str, str]:
    """'RP 90' -> ('90', 'Provincial'). Sin indicación es nacional."""
    limpio = str(texto or "").lower()
    numero = re.search(r"\d{1,4}", limpio)
    if not numero:
        raise NoSePuede("Indicá el número de la ruta, por ejemplo RN 16.")
    provincial = re.search(r"\brp\b|rp\s*\d|provincial", limpio)
    return numero.group(), "Provincial" if provincial else "Nacional"


def origen_de_ruta(texto) -> tuple[Origen, str, str]:
    numero, administra = leer_ruta(texto)
    nombre = f"{'RP' if administra == 'Provincial' else 'RN'} {numero}"
    traza = exigir(selectors_espaciales.traza_de_ruta(numero, administra))
    if not traza:
        raise NoSePuede(f"La {nombre} no figura en el Chaco en la red vial del IGN.")
    return Origen(traza, nombre, en_chaco=True, es_lugar=False), numero, administra


def ubicar_localidad(nombre: str, provincia) -> dict:
    filas = exigir(selectors.buscar_localidades(nombre, str(provincia or "Chaco")))
    if not filas:
        raise NoSePuede(f"No hay localidades que coincidan con «{nombre}».")
    return filas[0]


def resolver_origen(argumentos: dict) -> Origen:
    ruta = str(argumentos.get("ruta") or "").strip()
    lugar = str(argumentos.get("lugar") or "").strip()
    if bool(ruta) == bool(lugar):
        raise NoSePuede("Indicá una ruta o una localidad, solo una de las dos.")
    if ruta:
        return origen_de_ruta(ruta)[0]
    punto = ubicar_localidad(lugar, argumentos.get("provincia"))
    return Origen(
        f"SRID=4326;POINT({float(punto['lon'])} {float(punto['lat'])})",
        f"{punto['nombre']} ({punto['provincia']})",
        en_chaco=punto["provincia"] == "Chaco",
        es_lugar=True,
    )


def solo_en_chaco(argumentos: dict, origen: Origen) -> bool:
    """Por defecto se limita al Chaco cuando el origen está en la provincia."""
    pedido = argumentos.get("solo_chaco")
    return pedido if isinstance(pedido, bool) else origen.en_chaco


FILTRO = {
    "texto": {"type": "string", "description": "Solo elementos cuyo nombre o tipo lo contenga, ej. 'comisaria'."},
    "solo_chaco": {"type": "boolean", "description": "Limitar al Chaco. Por defecto, si el origen está allí."},
}


def filtro_de(argumentos: dict, origen: Origen) -> selectors_espaciales.Filtro:
    texto = str(argumentos.get("texto") or "").strip()
    return selectors_espaciales.Filtro(solo_en_chaco(argumentos, origen), texto)


def resumen_de(fila: dict) -> dict:
    """Lo que el modelo necesita saber de cada elemento encontrado."""
    atributos = fila["atributos"]
    dato = {"nombre": nombre_de(atributos), "distancia_km": round(fila["metros"] / 1000, 2)}
    if atributos.get("tipo") and atributos["tipo"] != dato["nombre"]:
        dato["tipo"] = atributos["tipo"]
    if atributos.get("canthab"):
        dato["habitantes"] = atributos["canthab"]
    return dato


def nombre_de(atributos: dict) -> str:
    return str(atributos.get("nombre") or atributos.get("tipo") or "Elemento sin nombre")


def etiquetas(filas: list[dict]) -> list[str]:
    """Rótulo de cada fila: una vez por nombre, sin genéricos y hasta un máximo, para no tapar el mapa."""
    usados: set[str] = set()
    rotulos = []
    for fila in filas:
        nombre = nombre_de(fila["atributos"])
        nuevo = nombre.lower() not in usados | NOMBRES_GENERICOS and len(usados) < ELEMENTOS_CON_ETIQUETA
        rotulos.append(nombre if nuevo else "")
        if nuevo:
            usados.add(nombre.lower())
    return rotulos


def trazo(rol: str, geojson: str | None, etiqueta: str = "") -> list[dict]:
    """Un elemento a dibujar (`area`, `origen`, `resultado` o `conexion`); lista vacía si no hay geometría."""
    if not geojson:
        return []
    return [{"rol": rol, "geometria": json.loads(geojson), "etiqueta": etiqueta}]


def accion_de_dibujo(etiqueta: str, trazos: list[dict]) -> dict:
    return {"tipo": "dibujo", "etiqueta": etiqueta, "trazos": trazos}
