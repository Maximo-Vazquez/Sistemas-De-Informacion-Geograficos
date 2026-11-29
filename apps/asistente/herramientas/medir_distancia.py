"""Mide en línea recta entre localidades y dibuja la medición en el mapa."""

import math
from itertools import pairwise

from .. import selectors
from ..pedido import Pedido
from .base import Resultado, definicion, error

# Mismo cálculo (esfera) que la herramienta "Medir distancia" del visor, `ol/sphere`.
RADIO_TERRESTRE_M = 6371008.8
LUGARES_MAXIMOS = 6

DEFINICION = definicion(
    "medir_distancia",
    "Mide en línea recta (no por camino) la distancia entre dos o más localidades, en el orden dado, y la "
    "dibuja en el mapa. Indicá la provincia de cada lugar que no sea del Chaco, por ejemplo Corrientes capital.",
    {
        "lugares": {
            "type": "array",
            "minItems": 2,
            "maxItems": LUGARES_MAXIMOS,
            "items": {
                "type": "object",
                "properties": {
                    "nombre": {"type": "string", "description": "Nombre de la localidad."},
                    "provincia": {"type": "string", "description": "Provincia preferida. Por defecto, Chaco."},
                },
                "required": ["nombre"],
                "additionalProperties": False,
            },
        }
    },
    ["lugares"],
)


def distancia_en_metros(desde: dict, hasta: dict) -> float:
    """Distancia sobre la esfera (haversine) entre dos puntos con `lon` y `lat` en grados."""
    latitud_desde, latitud_hasta = math.radians(desde["lat"]), math.radians(hasta["lat"])
    delta_longitud = math.radians(hasta["lon"] - desde["lon"])
    medio_arco = (
        math.sin((latitud_hasta - latitud_desde) / 2) ** 2
        + math.cos(latitud_desde) * math.cos(latitud_hasta) * math.sin(delta_longitud / 2) ** 2
    )
    return 2 * RADIO_TERRESTRE_M * math.asin(math.sqrt(medio_arco))


def _ubicar(lugar) -> tuple[dict | None, str]:
    """Devuelve la localidad encontrada, o el motivo por el que no se pudo ubicar."""
    nombre = str(lugar.get("nombre") or "").strip() if isinstance(lugar, dict) else ""
    if not nombre:
        return None, "Cada lugar necesita un nombre."
    filas = selectors.buscar_localidades(nombre, str(lugar.get("provincia") or "Chaco"))
    if filas is None:
        return None, "La base de datos de capas no responde."
    if not filas:
        return None, f"No hay localidades que coincidan con «{nombre}»."
    return filas[0], ""


def _nombre_completo(punto: dict) -> str:
    return f"{punto['nombre']} ({punto['provincia']})"


def _resultado(puntos: list[dict]) -> Resultado:
    tramos = [(desde, hasta, distancia_en_metros(desde, hasta)) for desde, hasta in pairwise(puntos)]
    total = sum(metros for _, _, metros in tramos)
    if total == 0:
        return error("Los lugares indicados son el mismo punto.")
    accion = {
        "tipo": "medicion",
        "puntos": [[punto["lon"], punto["lat"]] for punto in puntos],
        "metros": total,
        "etiqueta": " → ".join(punto["nombre"] for punto in puntos),
    }
    datos = {
        "tipo_de_distancia": "línea recta",
        "total_km": round(total / 1000, 2),
        "tramos": [
            {"desde": _nombre_completo(desde), "hasta": _nombre_completo(hasta), "km": round(metros / 1000, 2)}
            for desde, hasta, metros in tramos
        ],
    }
    return Resultado(datos, [accion])


def ejecutar(argumentos: dict, pedido: Pedido) -> Resultado:
    lugares = argumentos.get("lugares")
    if not isinstance(lugares, list) or not 2 <= len(lugares) <= LUGARES_MAXIMOS:
        return error(f"Indicá entre 2 y {LUGARES_MAXIMOS} lugares.")
    ubicados = [_ubicar(lugar) for lugar in lugares]
    motivo = next((motivo for _, motivo in ubicados if motivo), "")
    return error(motivo) if motivo else _resultado([punto for punto, _ in ubicados])
