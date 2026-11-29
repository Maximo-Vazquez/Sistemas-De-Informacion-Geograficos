"""Contrato común de las herramientas del asistente.

Cada módulo de `herramientas/` expone `DEFINICION` (esquema de function calling) y
`ejecutar(argumentos, pedido) -> Resultado`. `datos` vuelve al modelo; `acciones` viajan al
navegador, que las aplica sobre el mapa.
"""

from dataclasses import dataclass, field


class NoSePuede(ValueError):
    """La herramienta no puede responder: el mensaje vuelve al modelo como error."""


@dataclass(frozen=True)
class Resultado:
    datos: dict
    acciones: list[dict] = field(default_factory=list)


def error(mensaje: str) -> Resultado:
    return Resultado({"error": mensaje})


def definicion(nombre: str, descripcion: str, propiedades: dict, obligatorias: list[str]) -> dict:
    return {
        "type": "function",
        "function": {
            "name": nombre,
            "description": descripcion,
            "parameters": {
                "type": "object",
                "properties": propiedades,
                "required": obligatorias,
                "additionalProperties": False,
            },
        },
    }
