"""Deshacer altas del visor: solo los elementos que la misma sesión acaba de crear.

El navegador nunca manda un Delete. Django guarda en la sesión los identificadores que GeoServer
devolvió al insertar y, si se pide deshacer uno de ellos, arma la transacción de borrado.
"""

import json
import re
import xml.etree.ElementTree as ET
from xml.sax.saxutils import quoteattr

from django.conf import settings

from .services import GeoServerNoDisponible, TransaccionInvalida, nombre_local, reenviar_a_geoserver

SESION = "visor_altas"
# Altas recientes que se recuerdan por sesión.
MAXIMO = 20
IDENTIFICADOR = re.compile(r"^(?P<capa>[a-z0-9_]{1,63})\.(?P<numero>\d{1,12})$")


def _ids(xml: bytes, etiqueta: str) -> list[str]:
    try:
        raiz = ET.fromstring(xml)
    except ET.ParseError:
        return []
    return [nodo.get("fid", "") for nodo in raiz.iter() if nombre_local(nodo.tag) == etiqueta and nodo.get("fid")]


def _total_borrado(xml: bytes) -> int:
    try:
        raiz = ET.fromstring(xml)
    except ET.ParseError:
        return 0
    nodo = next((n for n in raiz.iter() if nombre_local(n.tag) == "totalDeleted"), None)
    return int(nodo.text) if nodo is not None and (nodo.text or "").strip().isdigit() else 0


def registrar(sesion, respuesta: bytes) -> list[str]:
    """Recuerda los identificadores que GeoServer devolvió al insertar."""
    nuevos = [fid for fid in _ids(respuesta, "FeatureId") if IDENTIFICADOR.match(fid)]
    if nuevos:
        sesion[SESION] = [*sesion.get(SESION, []), *nuevos][-MAXIMO:]
    return nuevos


def _transaccion_de_borrado(capa: str, fid: str) -> bytes:
    return (
        '<wfs:Transaction service="WFS" version="1.1.0" xmlns:wfs="http://www.opengis.net/wfs" '
        'xmlns:ogc="http://www.opengis.net/ogc">'
        f"<wfs:Delete typeName={quoteattr(capa)}><ogc:Filter><ogc:FeatureId fid={quoteattr(fid)}/></ogc:Filter>"
        "</wfs:Delete></wfs:Transaction>"
    ).encode()


def leer_id(cuerpo: bytes) -> str:
    try:
        datos = json.loads(cuerpo or b"{}")
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise TransaccionInvalida("El pedido no es JSON válido.") from error
    return str(datos.get("id") or "") if isinstance(datos, dict) else ""


def deshacer(sesion, fid: str) -> None:
    """Borra un elemento creado en esta sesión."""
    coincidencia = IDENTIFICADOR.match(fid or "")
    if not coincidencia or fid not in sesion.get(SESION, []):
        raise TransaccionInvalida("Solo se puede deshacer un elemento que agregaste en esta sesión.")
    capa = coincidencia["capa"]
    if capa not in settings.GEOSERVER_CAPAS_EDITABLES:
        raise TransaccionInvalida("Esa capa ya no admite cambios.")
    estado, cuerpo, _tipo = reenviar_a_geoserver(_transaccion_de_borrado(capa, fid))
    if estado != 200 or _total_borrado(cuerpo) != 1:
        raise GeoServerNoDisponible("GeoServer no quitó el elemento. Probá de nuevo.")
    sesion[SESION] = [otro for otro in sesion.get(SESION, []) if otro != fid]
