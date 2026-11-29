"""Ciclo del agente: el modelo pide herramientas, se ejecutan y se le devuelve el resultado.

`conversar` genera los eventos que el navegador recibe por streaming:
`estado`, `texto`, `accion` (para el mapa) y, al final, `fin` o `error`.
"""

import json
import logging
from collections.abc import Iterator

import openai

from . import herramientas, historial, proveedor
from .pedido import Pedido
from .prompts import instrucciones

logger = logging.getLogger(__name__)

# La última vuelta va sin herramientas para obligar a responder.
MAX_VUELTAS = 6

ESTADOS = {
    "activar_capas": "Cambiando capas…",
    "ir_a_lugar": "Buscando el lugar…",
    "analisis_rn11": "Leyendo el análisis de la RN 11…",
    "consultar_elementos": "Consultando la capa…",
    "medir_distancia": "Midiendo la distancia…",
    "elementos_a_distancia": "Analizando el área de influencia…",
    "mas_cercano": "Buscando lo más cercano…",
    "cruces_con_ruta": "Calculando los cruces…",
    "largo_en_chaco": "Midiendo el largo…",
    "preparar_elemento": "Preparando el elemento…",
}

# De lo más específico a lo general: gana el primero que coincide.
ERRORES = (
    (openai.AuthenticationError, "La clave de DeepSeek no es válida."),
    (openai.RateLimitError, "DeepSeek rechazó el pedido por límite de uso. Probá en un momento."),
    (openai.APIConnectionError, "No hay conexión con DeepSeek."),
    (openai.APIStatusError, "DeepSeek respondió con un error (revisá el saldo y el modelo configurado)."),
    (proveedor.RespuestaIncompleta, "La respuesta quedó incompleta. Intentá de nuevo."),
)

Evento = tuple[str, dict]


def _mensajes(pedido: Pedido, anteriores: list[dict]) -> list[dict]:
    mensajes = [{"role": "system", "content": instrucciones(pedido)}]
    for intercambio in anteriores:
        mensajes.append({"role": "user", "content": intercambio["usuario"]})
        mensajes.append({"role": "assistant", "content": intercambio["asistente"]})
    mensajes.append({"role": "user", "content": pedido.mensaje})
    return mensajes


def _argumentos(crudo: str) -> dict | None:
    try:
        valor = json.loads(crudo or "{}")
    except json.JSONDecodeError:
        return None
    return valor if isinstance(valor, dict) else None


def _usar_herramientas(llamadas: list[dict], pedido: Pedido, mensajes: list[dict]) -> Iterator[Evento]:
    for llamada in llamadas:
        nombre = llamada["function"]["name"]
        yield "estado", {"mensaje": ESTADOS.get(nombre, "Trabajando…")}
        argumentos = _argumentos(llamada["function"]["arguments"])
        if argumentos is None:
            resultado = herramientas.Resultado({"error": "Los argumentos no son un objeto JSON válido."})
        else:
            resultado = herramientas.ejecutar(nombre, argumentos, pedido)
        for accion in resultado.acciones:
            yield "accion", accion
        contenido = json.dumps(resultado.datos, ensure_ascii=False, default=str)
        mensajes.append({"role": "tool", "tool_call_id": llamada["id"], "content": contenido})


def _ciclo(pedido: Pedido, mensajes: list[dict], textos: list[str]) -> Iterator[Evento]:
    cliente = proveedor.crear_cliente()
    for vuelta in range(MAX_VUELTAS):
        yield "estado", {"mensaje": "Analizando los resultados…" if vuelta else "Pensando…"}
        turno = proveedor.Turno()
        disponibles = herramientas.DEFINICIONES if vuelta < MAX_VUELTAS - 1 else None
        separador = "\n\n" if textos else ""
        for parte in proveedor.pedir_turno(cliente, mensajes, disponibles, turno):
            yield "texto", {"delta": separador + parte}
            separador = ""
        if turno.texto:
            textos.append(turno.texto)
        if not turno.llamadas or disponibles is None:
            return
        mensajes.append(turno.como_mensaje())
        yield from _usar_herramientas(turno.llamadas_ordenadas, pedido, mensajes)


def _mensaje_de_error(error: Exception) -> str:
    return next(
        (texto for clase, texto in ERRORES if isinstance(error, clase)),
        "No se pudo completar la respuesta.",
    )


def conversar(pedido: Pedido, sesion) -> Iterator[Evento]:
    textos: list[str] = []
    try:
        yield from _ciclo(pedido, _mensajes(pedido, historial.leer(sesion)), textos)
    except Exception as error:
        logger.exception("Falló el asistente del visor")
        yield "error", {"mensaje": _mensaje_de_error(error)}
        return
    respuesta = "\n\n".join(textos).strip() or "Listo."
    historial.guardar(sesion, pedido.mensaje, respuesta)
    yield "fin", {"respuesta": respuesta}
