"""Prepara el alta de un elemento: completa el formulario del visor, pero nunca guarda.

La persona revisa los datos y aprieta "Guardar elemento", que usa la inserción WFS-T de siempre.
"""

from .. import selectors_espaciales
from ..pedido import Pedido, capas_editables
from . import espacial
from .base import NoSePuede, Resultado, definicion

# Vértices mínimos y máximos de cada geometría.
VERTICES = {"Point": (1, 1), "LineString": (2, 50), "Polygon": (3, 50)}
# Cada capa editable admite un solo tipo de geometría.
GEOMETRIA_DE_LA_CAPA = {"POINT": "Point", "LINE": "LineString", "POLYGON": "Polygon"}
# Relevamiento propio: una capa por tipo de geometría (ADR-0022).
CAPAS_PROPIAS = {
    "Point": "elementos_relevados_punto",
    "LineString": "elementos_relevados_linea",
    "Polygon": "elementos_relevados_poligono",
}
# Largo máximo de los campos de las tablas del relevamiento propio.
LARGOS = {"nombre": 120, "categoria": 60, "descripcion": 500}

DEFINICION = definicion(
    "preparar_elemento",
    "Deja listo un elemento nuevo en el formulario 'Agregar elemento' para que la persona lo revise y lo guarde. "
    "No guarda nada. Sin ubicaciones, la persona dibuja la geometría en el mapa.",
    {
        "nombre": {"type": "string"},
        "capa": {
            "type": "string",
            "description": "Una de las capas donde se puede cargar. Por defecto, la del relevamiento propio "
            "que corresponde a la geometría.",
        },
        "categoria": {"type": "string"},
        "descripcion": {"type": "string"},
        "geometria": {"type": "string", "enum": list(VERTICES), "description": "Por defecto, la de la capa o Point."},
        "ubicaciones": {
            "type": "array",
            "description": "Vértices en orden. Cada uno es una localidad (lugar) o coordenadas (lat y lon).",
            "items": {
                "type": "object",
                "properties": {
                    "lugar": {"type": "string"},
                    "provincia": {"type": "string"},
                    "lat": {"type": "number"},
                    "lon": {"type": "number"},
                },
                "additionalProperties": False,
            },
        },
    },
    ["nombre"],
)


def _valores(argumentos: dict) -> dict:
    valores = {campo: str(argumentos.get(campo) or "").strip()[:largo] for campo, largo in LARGOS.items()}
    if not valores["nombre"]:
        raise NoSePuede("Falta el nombre del elemento.")
    return {campo: valor for campo, valor in valores.items() if valor}


def _coordenada(valor, limite: int) -> float:
    if not isinstance(valor, int | float) or abs(valor) > limite:
        raise NoSePuede("Las coordenadas deben ser grados decimales válidos (lat y lon).")
    return float(valor)


def _vertice(ubicacion) -> list[float]:
    if not isinstance(ubicacion, dict):
        raise NoSePuede("Cada ubicación debe indicar un lugar o coordenadas.")
    lugar = str(ubicacion.get("lugar") or "").strip()
    if lugar:
        punto = espacial.ubicar_localidad(lugar, ubicacion.get("provincia"))
        return [punto["lon"], punto["lat"]]
    return [_coordenada(ubicacion.get("lon"), 180), _coordenada(ubicacion.get("lat"), 90)]


def _vertices(ubicaciones, geometria: str) -> list[list[float]]:
    if not ubicaciones:
        return []
    minimo, maximo = VERTICES[geometria]
    if not isinstance(ubicaciones, list) or not minimo <= len(ubicaciones) <= maximo:
        raise NoSePuede(f"La geometría {geometria} necesita entre {minimo} y {maximo} ubicaciones.")
    return [_vertice(ubicacion) for ubicacion in ubicaciones]


def _capa(pedida: str, geometria, pedido: Pedido) -> str:
    editables = capas_editables(pedido)
    if not editables:
        raise NoSePuede("No hay una capa editable publicada.")
    # En el relevamiento propio, la geometría decide la capa (ADR-0022).
    propia = CAPAS_PROPIAS.get(geometria or "Point")
    if (not pedida or pedida in CAPAS_PROPIAS.values()) and propia in editables:
        return propia
    capa = pedida or editables[0]
    if capa not in editables:
        raise NoSePuede(f"En esa capa no se pueden cargar elementos. Capas habilitadas: {', '.join(editables)}.")
    return capa


def _geometria(pedida, capa: str) -> str:
    fija = GEOMETRIA_DE_LA_CAPA.get(espacial.exigir(selectors_espaciales.tipo_de_capa(capa)))
    geometria = pedida or fija or "Point"
    if geometria not in VERTICES:
        raise NoSePuede(f"La geometría debe ser una de: {', '.join(VERTICES)}.")
    if fija and geometria != fija:
        raise NoSePuede(f"La capa {capa} solo admite geometrías de tipo {fija}.")
    return geometria


def _que_falta(capa: str, con_ubicacion: bool) -> str:
    pasos = [] if con_ubicacion else ["dibuje la geometría en el mapa"]
    if capa not in CAPAS_PROPIAS.values():
        pasos.append("complete los campos obligatorios del formulario (por ejemplo, el tipo)")
    pasos.append("revise y apriete Guardar elemento")
    return f"Que la persona {', '.join(pasos)}."


def ejecutar(argumentos: dict, pedido: Pedido) -> Resultado:
    capa = _capa(str(argumentos.get("capa") or "").strip(), argumentos.get("geometria"), pedido)
    geometria = _geometria(argumentos.get("geometria"), capa)
    valores = _valores(argumentos)
    puntos = _vertices(argumentos.get("ubicaciones"), geometria)
    accion = {"tipo": "alta", "capa": capa, "geometria": geometria, "puntos": puntos, "valores": valores}
    datos = {
        "preparado": True,
        "guardado": False,
        "capa": capa,
        "falta": _que_falta(capa, bool(puntos)),
        "valores": valores,
    }
    return Resultado(datos, [accion])
