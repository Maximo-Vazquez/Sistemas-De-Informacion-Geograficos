"""Conexión con DeepSeek (API compatible con OpenAI): pide un turno y lo entrega en streaming.

Adaptado del chat del proyecto chatbotOperativa del equipo (ADR-0018).
"""

from collections.abc import Iterator
from dataclasses import dataclass, field

from django.conf import settings
from openai import OpenAI

MAX_TOKENS = 2048
TEMPERATURA = 0.3
ESPERA_SEGUNDOS = 60


class RespuestaIncompleta(RuntimeError):
    pass


@dataclass
class Turno:
    """Lo que el modelo dijo y pidió en una vuelta del ciclo."""

    partes: list[str] = field(default_factory=list)
    # El proveedor manda cada llamada en fragmentos: se arman por posición.
    llamadas: dict[int, dict] = field(default_factory=dict)

    @property
    def texto(self) -> str:
        return "".join(self.partes)

    @property
    def llamadas_ordenadas(self) -> list[dict]:
        return [self.llamadas[posicion] for posicion in sorted(self.llamadas)]

    def como_mensaje(self) -> dict:
        return {"role": "assistant", "content": self.texto or None, "tool_calls": self.llamadas_ordenadas}


def crear_cliente() -> OpenAI:
    return OpenAI(api_key=settings.DEEPSEEK_API_KEY, base_url=settings.DEEPSEEK_BASE_URL, timeout=ESPERA_SEGUNDOS)


def _acumular(llamadas: dict[int, dict], fragmento) -> None:
    llamada = llamadas.setdefault(
        fragmento.index, {"id": "", "type": "function", "function": {"name": "", "arguments": ""}}
    )
    llamada["id"] = fragmento.id or llamada["id"]
    if fragmento.function:
        llamada["function"]["name"] += fragmento.function.name or ""
        llamada["function"]["arguments"] += fragmento.function.arguments or ""


def pedir_turno(cliente, mensajes: list[dict], herramientas: list[dict] | None, turno: Turno) -> Iterator[str]:
    """Entrega el texto a medida que llega y deja en `turno` lo acumulado."""
    parametros = {
        "model": settings.DEEPSEEK_MODEL,
        "messages": mensajes,
        "max_tokens": MAX_TOKENS,
        "temperature": TEMPERATURA,
        "stream": True,
        "extra_body": {"thinking": {"type": "disabled"}},
    }
    if herramientas:
        parametros.update(tools=herramientas, tool_choice="auto")
    motivo_de_fin = None
    for fragmento in cliente.chat.completions.create(**parametros):
        for eleccion in fragmento.choices or []:
            motivo_de_fin = eleccion.finish_reason or motivo_de_fin
            for llamada in eleccion.delta.tool_calls or []:
                _acumular(turno.llamadas, llamada)
            if eleccion.delta.content:
                turno.partes.append(eleccion.delta.content)
                yield eleccion.delta.content
    if turno.llamadas and motivo_de_fin != "tool_calls":
        raise RespuestaIncompleta("La llamada a herramienta quedó truncada.")
