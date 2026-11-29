"""Elementos de una capa más cercanos a una localidad o a una ruta."""

from .. import selectors_espaciales
from ..pedido import Pedido
from . import espacial
from .base import NoSePuede, Resultado, definicion

CANTIDAD_MAXIMA = 5

DEFINICION = definicion(
    "mas_cercano",
    "Encuentra los elementos de una capa más cercanos (en línea recta) a una localidad o a una ruta, "
    "y dibuja la unión con cada uno.",
    {
        "capa": {"type": "string", "description": "Nombre técnico de la capa donde buscar."},
        **espacial.ORIGEN,
        "cantidad": {"type": "integer", "minimum": 1, "maximum": CANTIDAD_MAXIMA},
        **espacial.FILTRO,
    },
    ["capa"],
)


def ejecutar(argumentos: dict, pedido: Pedido) -> Resultado:
    capa = str(argumentos.get("capa") or "")
    espacial.validar_capa(capa, pedido)
    origen = espacial.resolver_origen(argumentos)
    cantidad = argumentos.get("cantidad")
    cantidad = min(max(cantidad, 1), CANTIDAD_MAXIMA) if isinstance(cantidad, int) else 1
    # Buscando localidades desde una localidad, ella misma no cuenta.
    minimo = 1.0 if capa == "localidades" and origen.es_lugar else 0.0
    filtro = espacial.filtro_de(argumentos, origen)
    filas = espacial.exigir(
        selectors_espaciales.elementos_mas_cercanos(capa, origen.geometria, filtro, minimo, cantidad)
    )
    if not filas:
        raise NoSePuede("No hay elementos de esa capa que cumplan lo pedido.")
    cercanos = [espacial.resumen_de(fila) for fila in filas]
    trazos = espacial.trazo("origen", espacial.exigir(selectors_espaciales.geojson_de(origen.geometria)))
    for fila, cercano in zip(filas, cercanos, strict=True):
        trazos += espacial.trazo("conexion", fila["conexion"], f"{cercano['distancia_km']:g} km")
        trazos += espacial.trazo("resultado", fila["geojson"], cercano["nombre"])
    datos = {
        "capa": capa,
        "origen": origen.descripcion,
        "filtro_de_texto": filtro.texto,
        "tipo_de_distancia": "línea recta",
        "cercanos": cercanos,
    }
    resumen = f"Más cercano de «{pedido.capas[capa]}» a {origen.descripcion}: {cercanos[0]['nombre']}"
    return Resultado(datos, [espacial.accion_de_dibujo(resumen, trazos)])
