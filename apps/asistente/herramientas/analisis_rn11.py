"""Resultados del análisis de la RN 11 (punto b), los mismos que muestra el panel."""

from apps.administracion.selectors import analisis_rn11

from ..pedido import Pedido
from .base import Resultado, definicion, error

SECCIONES = ("resumen", "localidades", "puentes")

DEFINICION = definicion(
    "analisis_rn11",
    "Datos del análisis de la Ruta Nacional 11 en el Chaco. `resumen`: kilómetros de traza, población "
    "hasta 10 km y de 10 a 20 km (excluyentes) y cantidad de puentes. `localidades`: las del área de "
    "influencia con distancia y habitantes. `puentes`: número, km de la traza, curso de agua y localidad cercana.",
    {"seccion": {"type": "string", "enum": list(SECCIONES)}},
    ["seccion"],
)


def ejecutar(argumentos: dict, pedido: Pedido) -> Resultado:
    seccion = argumentos.get("seccion")
    if seccion not in SECCIONES:
        return error(f"La sección debe ser una de: {', '.join(SECCIONES)}.")
    analisis = analisis_rn11()
    if analisis is None:
        return error("El análisis de la RN 11 no está disponible en la base de datos.")
    return Resultado({seccion: analisis[seccion]})
