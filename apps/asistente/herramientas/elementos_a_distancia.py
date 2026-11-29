"""Área de influencia: elementos de una capa a cierta distancia de una ruta o una localidad."""

from .. import selectors_espaciales
from ..pedido import Pedido
from . import espacial
from .base import NoSePuede, Resultado, definicion

RADIO_MAXIMO_KM = 100
LISTADOS = 20

DEFINICION = definicion(
    "elementos_a_distancia",
    "Área de influencia: cuenta, lista y dibuja los elementos de una capa que están a menos de radio_km de una "
    "ruta (su traza en el Chaco) o de una localidad. Con la capa localidades suma la población (Censo 2001).",
    {
        "capa": {"type": "string", "description": "Nombre técnico de la capa, por ejemplo edif_educacion."},
        "radio_km": {"type": "number", "minimum": 0.1, "maximum": RADIO_MAXIMO_KM},
        **espacial.ORIGEN,
        **espacial.FILTRO,
    },
    ["capa", "radio_km"],
)


def _radio(valor) -> float:
    if not isinstance(valor, int | float) or not 0 < valor <= RADIO_MAXIMO_KM:
        raise NoSePuede(f"El radio debe ser un número de kilómetros entre 0 y {RADIO_MAXIMO_KM}.")
    return float(valor)


def ejecutar(argumentos: dict, pedido: Pedido) -> Resultado:
    capa = str(argumentos.get("capa") or "")
    espacial.validar_capa(capa, pedido)
    radio = _radio(argumentos.get("radio_km"))
    origen = espacial.resolver_origen(argumentos)
    filtro = espacial.filtro_de(argumentos, origen)
    metros = radio * 1000
    filas = espacial.exigir(selectors_espaciales.elementos_en_radio(capa, origen.geometria, metros, filtro))
    area = espacial.exigir(selectors_espaciales.area_de_influencia(origen.geometria, metros, filtro.solo_chaco))
    total = filas[0]["total"] if filas else 0
    datos = {
        "capa": capa,
        "origen": origen.descripcion,
        "radio_km": radio,
        "solo_chaco": filtro.solo_chaco,
        "filtro_de_texto": filtro.texto,
        "total": total,
        "mas_proximos": [espacial.resumen_de(fila) for fila in filas[:LISTADOS]],
    }
    if capa == "localidades":
        datos["poblacion"] = {
            "habitantes": int(filas[0]["habitantes"] or 0) if filas else 0,
            "localidades_con_dato": filas[0]["con_dato"] if filas else 0,
            "fuente": "Censo 2001",
        }
    trazos = espacial.trazo("area", area["area"]) + espacial.trazo("origen", area["origen"])
    for fila, etiqueta in zip(filas, espacial.etiquetas(filas), strict=True):
        trazos += espacial.trazo("resultado", fila["geojson"], etiqueta)
    resumen = f"{total} de «{pedido.capas[capa]}» a menos de {radio:g} km de {origen.descripcion}"
    return Resultado(datos, [espacial.accion_de_dibujo(resumen, trazos)])
