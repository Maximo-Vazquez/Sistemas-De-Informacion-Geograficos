"""Registro de herramientas: para sumar una, crear su módulo y agregarlo a MODULOS."""

import logging

from ..pedido import Pedido
from . import (
    activar_capas,
    analisis_rn11,
    consultar_elementos,
    cruces_con_ruta,
    elementos_a_distancia,
    ir_a_lugar,
    largo_en_chaco,
    mas_cercano,
    medir_distancia,
    preparar_elemento,
)
from .base import NoSePuede, Resultado, error

logger = logging.getLogger(__name__)

MODULOS = (
    activar_capas,
    ir_a_lugar,
    analisis_rn11,
    consultar_elementos,
    medir_distancia,
    elementos_a_distancia,
    mas_cercano,
    cruces_con_ruta,
    largo_en_chaco,
    preparar_elemento,
)
DEFINICIONES = [modulo.DEFINICION for modulo in MODULOS]
_REGISTRO = {modulo.DEFINICION["function"]["name"]: modulo.ejecutar for modulo in MODULOS}

__all__ = ["DEFINICIONES", "Resultado", "ejecutar"]


def ejecutar(nombre: str, argumentos: dict, pedido: Pedido) -> Resultado:
    """Un fallo de la herramienta vuelve al modelo como dato: no corta la conversación."""
    herramienta = _REGISTRO.get(nombre)
    if herramienta is None:
        return error(f"La herramienta {nombre} no existe.")
    try:
        return herramienta(argumentos, pedido)
    except NoSePuede as motivo:
        return error(str(motivo))
    except Exception:
        logger.exception("Falló la herramienta %s", nombre)
        return error(f"La herramienta {nombre} falló.")
