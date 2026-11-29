"""Prepara el alta de un elemento: completa el formulario del visor, pero nunca guarda.

La persona revisa los datos y aprieta "Guardar elemento", que usa la inserción WFS-T de siempre.
"""

from django.conf import settings

from ..pedido import Pedido
from . import espacial
from .base import NoSePuede, Resultado, definicion

# Vértices mínimos y máximos de cada geometría.
VERTICES = {"Point": (1, 1), "LineString": (2, 50), "Polygon": (3, 50)}
# Largo máximo de los campos de la tabla elementos_relevados.
LARGOS = {"nombre": 120, "categoria": 60, "descripcion": 500}

DEFINICION = definicion(
    "preparar_elemento",
    "Deja listo un elemento nuevo en el formulario 'Agregar elemento' para que la persona lo revise y lo guarde. "
    "No guarda nada. Sin ubicaciones, la persona dibuja la geometría en el mapa.",
    {
        "nombre": {"type": "string"},
        "categoria": {"type": "string"},
        "descripcion": {"type": "string"},
        "geometria": {"type": "string", "enum": list(VERTICES), "description": "Por defecto, Point."},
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


def ejecutar(argumentos: dict, pedido: Pedido) -> Resultado:
    capa = next((nombre for nombre in settings.GEOSERVER_CAPAS_EDITABLES if nombre in pedido.capas), "")
    if not capa:
        raise NoSePuede("No hay una capa editable publicada.")
    geometria = argumentos.get("geometria") or "Point"
    if geometria not in VERTICES:
        raise NoSePuede(f"La geometría debe ser una de: {', '.join(VERTICES)}.")
    valores = _valores(argumentos)
    puntos = _vertices(argumentos.get("ubicaciones"), geometria)
    accion = {"tipo": "alta", "capa": capa, "geometria": geometria, "puntos": puntos, "valores": valores}
    datos = {
        "preparado": True,
        "guardado": False,
        "falta": "Que la persona revise y apriete Guardar elemento."
        if puntos
        else "Que la persona dibuje la geometría en el mapa y apriete Guardar elemento.",
        "valores": valores,
    }
    return Resultado(datos, [accion])
