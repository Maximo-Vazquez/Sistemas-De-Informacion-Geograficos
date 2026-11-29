"""Cuenta y lista elementos de una capa del IGN, con sus atributos."""

import re

from .. import selectors
from ..pedido import Pedido
from .base import Resultado, definicion, error

LIMITE_MAXIMO = 20
ZOOM_ELEMENTO = 13

# Atributos técnicos del IGN que no aportan a la respuesta (mismo criterio que el visor).
TECNICOS = re.compile(
    r"^(gid|prov|codloc|coddepto|cell_name|group|rotation|sp|datum|ac|coord|t_act|progreso|cargo|"
    r"responsabl|operador|dataset|fclass|signo|escala|length|shape_area|coincide|cante_div|de_carga|igds_.*)$"
)

DEFINICION = definicion(
    "consultar_elementos",
    "Cuenta y lista elementos de una capa (por ejemplo red_vial, curso_de_agua_hid, puente_red_vial_puntos, "
    "edificio_de_salud_ips). Devuelve el total y hasta 20 elementos con sus atributos. Si hay una sola "
    "coincidencia, centra el mapa en ella. Un 0 en largo, capacidad o gálibo significa sin dato. "
    "Para el análisis de la RN 11 usá analisis_rn11.",
    {
        "capa": {"type": "string", "description": "Nombre técnico de la capa según el catálogo."},
        "nombre": {"type": "string", "description": "Filtra por parte del nombre del elemento."},
        "en_chaco": {"type": "boolean", "description": "Solo elementos que tocan la Provincia del Chaco."},
        "limite": {"type": "integer", "minimum": 1, "maximum": LIMITE_MAXIMO},
    },
    ["capa"],
)


def _limite(valor) -> int:
    return min(max(valor, 1), LIMITE_MAXIMO) if isinstance(valor, int) else 10


def _atributos(crudos: dict) -> dict:
    return {clave: valor for clave, valor in crudos.items() if valor not in (None, "") and not TECNICOS.match(clave)}


def _validar(capa: str, nombre: str, pedido: Pedido) -> str:
    """Devuelve el motivo por el que no se puede consultar, o una cadena vacía."""
    if capa not in pedido.capas:
        return f"La capa {capa} no está en el catálogo."
    columnas = selectors.columnas_de_capa(capa)
    sin_nombre = bool(nombre) and "nombre" not in (columnas or ())
    motivos = (
        (columnas is None, "La base de datos de capas no responde."),
        (not columnas, f"La capa {capa} no se puede consultar por esta herramienta."),
        (sin_nombre, f"La capa {capa} no tiene nombre: consultala sin ese filtro."),
    )
    return next((motivo for falla, motivo in motivos if falla), "")


def ejecutar(argumentos: dict, pedido: Pedido) -> Resultado:
    capa = str(argumentos.get("capa") or "")
    nombre = str(argumentos.get("nombre") or "").strip()
    motivo = _validar(capa, nombre, pedido)
    if motivo:
        return error(motivo)
    en_chaco = argumentos.get("en_chaco") is True
    filas = selectors.buscar_elementos(capa, nombre, en_chaco, _limite(argumentos.get("limite")))
    if filas is None:
        return error("No se pudo completar la consulta en la base de datos.")
    total = filas[0]["total"] if filas else 0
    acciones = []
    if total:
        acciones.append({"tipo": "capas", "mostrar": [capa], "ocultar": [], "soloEstas": False})
    if total == 1:
        acciones.append(
            {
                "tipo": "centrar",
                "lon": filas[0]["lon"],
                "lat": filas[0]["lat"],
                "zoom": ZOOM_ELEMENTO,
                "etiqueta": str(filas[0]["atributos"].get("nombre") or pedido.capas[capa]),
            }
        )
    elementos = [_atributos(fila["atributos"]) for fila in filas]
    return Resultado({"capa": capa, "total": total, "listados": len(elementos), "elementos": elementos}, acciones)
