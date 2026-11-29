"""Conversación del asistente, guardada en la sesión de Django."""

from django.conf import settings
from django.urls import reverse

CLAVE = "asistente_historial"
# Intercambios que se conservan y se reenvían al modelo.
LARGO_MAXIMO = 8


def leer(sesion) -> list[dict]:
    return sesion.get(CLAVE, [])


def guardar(sesion, mensaje: str, respuesta: str) -> None:
    """Se llama al terminar el streaming, cuando el middleware ya no guarda la sesión."""
    sesion[CLAVE] = [*leer(sesion), {"usuario": mensaje, "asistente": respuesta}][-LARGO_MAXIMO:]
    sesion.save()


def borrar(sesion) -> None:
    sesion.pop(CLAVE, None)


def datos_asistente(sesion) -> dict:
    """Lo que necesita el panel de chat del visor."""
    return {
        "url": reverse("asistente:mensaje"),
        "reiniciarUrl": reverse("asistente:reiniciar"),
        "disponible": bool(settings.DEEPSEEK_API_KEY),
        "historial": leer(sesion),
    }
