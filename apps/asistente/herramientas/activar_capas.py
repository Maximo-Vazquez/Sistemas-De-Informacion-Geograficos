"""Muestra y oculta capas del visor."""

from ..pedido import Pedido
from .base import Resultado, definicion, error

_LISTA = {"type": "array", "items": {"type": "string"}}

DEFINICION = definicion(
    "activar_capas",
    "Muestra u oculta capas en el mapa. Usá los nombres técnicos del catálogo de capas.",
    {
        "mostrar": {**_LISTA, "description": "Capas a encender."},
        "ocultar": {**_LISTA, "description": "Capas a sacar del mapa."},
        "solo_estas": {
            "type": "boolean",
            "description": "Si es true, se sacan todas las demás y quedan solo las de `mostrar`.",
        },
    },
    [],
)


def _nombres(valor) -> list[str]:
    return [nombre for nombre in valor if isinstance(nombre, str)] if isinstance(valor, list) else []


def ejecutar(argumentos: dict, pedido: Pedido) -> Resultado:
    mostrar = _nombres(argumentos.get("mostrar"))
    ocultar = _nombres(argumentos.get("ocultar"))
    desconocidas = [nombre for nombre in mostrar + ocultar if nombre not in pedido.capas]
    if desconocidas:
        return error(f"Capas inexistentes: {', '.join(desconocidas)}. No se cambió el mapa.")
    solo_estas = argumentos.get("solo_estas") is True and bool(mostrar)
    if not (mostrar or ocultar):
        return error("Indicá al menos una capa para mostrar u ocultar.")
    accion = {"tipo": "capas", "mostrar": mostrar, "ocultar": ocultar, "soloEstas": solo_estas}
    return Resultado({"ok": True, "mostradas": mostrar, "ocultadas": ocultar, "solo_estas": solo_estas}, [accion])
