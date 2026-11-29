"""Kilómetros dentro del Chaco de una ruta o de una capa de líneas."""

from .. import selectors_espaciales
from ..pedido import Pedido
from . import espacial
from .base import NoSePuede, Resultado, definicion

DEFINICION = definicion(
    "largo_en_chaco",
    "Mide y dibuja los kilómetros que tiene dentro del Chaco una ruta, o una capa de líneas (ríos, ferrocarril, "
    "líneas eléctricas) opcionalmente filtrada por nombre. Indicá ruta o capa, no ambas.",
    {
        "ruta": espacial.RUTA,
        "capa": {"type": "string", "description": "Capa de líneas, por ejemplo curso_de_agua_hid."},
        "nombre": {"type": "string", "description": "Con capa: parte del nombre, por ejemplo Bermejo."},
    },
    [],
)


def _de_ruta(texto: str) -> Resultado:
    origen = espacial.origen_de_ruta(texto)[0]
    traza = espacial.exigir(selectors_espaciales.largo_de_traza(origen.geometria))
    km = round(traza["km"], 2)
    accion = espacial.accion_de_dibujo(
        f"{origen.descripcion}: {km:g} km en el Chaco",
        espacial.trazo("origen", traza["geojson"], f"{origen.descripcion}: {km:g} km"),
    )
    return Resultado({"ruta": origen.descripcion, "km_en_el_chaco": km}, [accion])


def _de_capa(capa: str, nombre: str, pedido: Pedido) -> Resultado:
    espacial.validar_capa(capa, pedido, ("LINE",))
    filas = espacial.exigir(selectors_espaciales.largo_en_chaco(capa, nombre))
    if not filas:
        raise NoSePuede("No hay elementos de esa capa con ese nombre dentro del Chaco.")
    total = round(filas[0]["total_km"], 2)
    datos = {
        "capa": capa,
        "filtro_de_nombre": nombre,
        "km_totales_en_el_chaco": total,
        "cantidad_de_nombres": filas[0]["nombres"],
        "mas_largos": [{"nombre": fila["nombre"], "km": round(fila["km"], 2)} for fila in filas],
    }
    trazos = [trazo for fila in filas for trazo in espacial.trazo("origen", fila["geojson"])]
    resumen = f"«{pedido.capas[capa]}»{f' ({nombre})' if nombre else ''}: {total:g} km en el Chaco"
    return Resultado(datos, [espacial.accion_de_dibujo(resumen, trazos)])


def ejecutar(argumentos: dict, pedido: Pedido) -> Resultado:
    ruta = str(argumentos.get("ruta") or "").strip()
    capa = str(argumentos.get("capa") or "").strip()
    if bool(ruta) == bool(capa):
        raise NoSePuede("Indicá una ruta o una capa de líneas, solo una de las dos.")
    return _de_ruta(ruta) if ruta else _de_capa(capa, str(argumentos.get("nombre") or "").strip(), pedido)
