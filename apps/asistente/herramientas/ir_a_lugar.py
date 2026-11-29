"""Busca una localidad en la capa del IGN y centra el mapa en ella."""

from .. import selectors
from ..pedido import Pedido
from .base import Resultado, definicion, error

ZOOM_LOCALIDAD = 12

DEFINICION = definicion(
    "ir_a_lugar",
    "Busca una localidad por nombre y centra el mapa en la primera coincidencia. "
    "Prioriza la provincia indicada y devuelve hasta 5 candidatas con habitantes (Censo 2001).",
    {
        "nombre": {"type": "string", "description": "Nombre o parte del nombre de la localidad."},
        "provincia": {"type": "string", "description": "Provincia preferida. Por defecto, Chaco."},
    },
    ["nombre"],
)


def ejecutar(argumentos: dict, pedido: Pedido) -> Resultado:
    nombre = str(argumentos.get("nombre") or "").strip()
    if not nombre:
        return error("Falta el nombre de la localidad.")
    lugares = selectors.buscar_localidades(nombre, str(argumentos.get("provincia") or "Chaco"))
    if lugares is None:
        return error("La base de datos de capas no responde.")
    if not lugares:
        return error(f"No hay localidades que coincidan con «{nombre}».")
    elegido = lugares[0]
    accion = {
        "tipo": "centrar",
        "lon": elegido["lon"],
        "lat": elegido["lat"],
        "zoom": ZOOM_LOCALIDAD,
        "etiqueta": f"{elegido['nombre']} ({elegido['provincia']})",
    }
    return Resultado({"centrado_en": accion["etiqueta"], "coincidencias": lugares}, [accion])
