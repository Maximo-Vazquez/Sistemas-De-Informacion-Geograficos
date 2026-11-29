"""Dónde corta una ruta a los elementos de otra capa (ríos, vías, líneas eléctricas, otras rutas)."""

from collections import Counter

from .. import selectors_espaciales
from ..pedido import Pedido
from . import espacial
from .base import Resultado, definicion

NOMBRES_LISTADOS = 30

DEFINICION = definicion(
    "cruces_con_ruta",
    "Intersección de una ruta (su traza en el Chaco) con una capa de líneas o polígonos, por ejemplo "
    "curso_de_agua_hid, red_ferroviaria, red_vial o lineas_de_conduccion_ene. Cuenta, lista y marca los cruces. "
    "Un cruce no implica que haya un puente.",
    {"ruta": espacial.RUTA, "capa": {"type": "string", "description": "Capa que se cruza con la ruta."}},
    ["ruta", "capa"],
)


def ejecutar(argumentos: dict, pedido: Pedido) -> Resultado:
    capa = str(argumentos.get("capa") or "")
    espacial.validar_capa(capa, pedido, ("LINE", "POLYGON"))
    origen, numero, administra = espacial.origen_de_ruta(argumentos.get("ruta"))
    filas = espacial.exigir(selectors_espaciales.cruces_con_ruta(capa, origen.geometria, numero, administra))
    total = filas[0]["total"] if filas else 0
    nombres = Counter(espacial.nombre_de(fila["atributos"]) for fila in filas)
    datos = {
        "ruta": origen.descripcion,
        "capa": capa,
        "puntos_de_cruce": total,
        "elementos_distintos_de_la_capa": filas[0]["elementos"] if filas else 0,
        "cruces_por_nombre": dict(nombres.most_common(NOMBRES_LISTADOS)),
    }
    trazos = espacial.trazo("origen", espacial.exigir(selectors_espaciales.geojson_de(origen.geometria)))
    for fila, etiqueta in zip(filas, espacial.etiquetas(filas), strict=True):
        trazos += espacial.trazo("resultado", fila["geojson"], etiqueta)
    resumen = f"{total} cruces de {origen.descripcion} con «{pedido.capas[capa]}»"
    return Resultado(datos, [espacial.accion_de_dibujo(resumen, trazos)])
