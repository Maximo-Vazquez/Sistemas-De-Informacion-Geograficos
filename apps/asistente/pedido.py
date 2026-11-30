"""Lectura y validación del pedido que envía el panel de chat del visor."""

import json
import re
from dataclasses import dataclass

from django.conf import settings

LARGO_MAXIMO_MENSAJE = 1000
CAPAS_MAXIMAS = 120
NOMBRE_DE_CAPA = re.compile(r"^[a-z0-9_]{1,63}$")


class PedidoInvalido(ValueError):
    pass


@dataclass(frozen=True)
class Pedido:
    mensaje: str
    # Capas que publica GeoServer según el navegador: nombre técnico -> título legible.
    capas: dict[str, str]
    # Capas visibles en el mapa al momento de preguntar.
    activas: list[str]


def capas_editables(pedido: Pedido) -> list[str]:
    """Las capas publicadas donde se puede cargar, en el orden de GEOSERVER_CAPAS_EDITABLES."""
    return [nombre for nombre in settings.GEOSERVER_CAPAS_EDITABLES if nombre in pedido.capas]


def _capas(crudo) -> dict[str, str]:
    if not isinstance(crudo, list):
        return {}
    capas = {}
    for item in crudo[:CAPAS_MAXIMAS]:
        if isinstance(item, dict) and NOMBRE_DE_CAPA.match(str(item.get("nombre", ""))):
            capas[item["nombre"]] = " ".join(str(item.get("titulo", "")).split())[:80]
    return capas


def leer_pedido(cuerpo: bytes) -> Pedido:
    try:
        datos = json.loads(cuerpo or b"{}")
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise PedidoInvalido("El pedido no es JSON válido.") from error
    if not isinstance(datos, dict):
        raise PedidoInvalido("El pedido no es JSON válido.")
    mensaje = str(datos.get("mensaje") or "").strip()
    if not mensaje:
        raise PedidoInvalido("Escribí un mensaje.")
    if len(mensaje) > LARGO_MAXIMO_MENSAJE:
        raise PedidoInvalido(f"El mensaje supera los {LARGO_MAXIMO_MENSAJE} caracteres.")
    capas = _capas(datos.get("capas"))
    activas = datos.get("activas") if isinstance(datos.get("activas"), list) else []
    return Pedido(mensaje, capas, [nombre for nombre in activas if isinstance(nombre, str) and nombre in capas])
