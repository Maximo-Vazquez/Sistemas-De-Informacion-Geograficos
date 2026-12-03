"""Simbología de las capas SIG IGN 250 en SLD 1.0, para la leyenda por clases del visor.

Las capas con un atributo que las clasifica (tipo de camino, régimen del agua, tipo de
localidad…) tienen una regla por clase; el resto, un símbolo propio según su tema. Cada
clase va en su propio FeatureTypeStyle: así se dibujan en orden (lo menor abajo) y la
leyenda de GeoServer muestra cada título.
"""

from dataclasses import dataclass, field
from xml.sax.saxutils import escape

from pictogramas_ign import marca

# Paleta por tema. Los colores viven acá porque los dibuja GeoServer, no el frontend.
AGUA, AGUA_CLARA, AGUA_RELLENO, BANADO = "#226995", "#599abd", "#b9e1ed", "#90c5b8"
BORDE_PUNTO = "#ffffff"
TEXTO, HALO = "#222222", "#ffffff"


@dataclass(frozen=True)
class Clase:
    titulo: str
    simbolos: str
    valores: tuple[str, ...] = ()  # vacío: sin filtro (o el resto, si `resto`)
    resto: bool = False
    escala_max: int | None = None  # se dibuja solo con escala mayor que 1:escala_max


@dataclass(frozen=True)
class Estilo:
    titulo: str
    clases: list[Clase]
    atributo: str = ""
    etiqueta: str = field(default="")  # atributo a rotular en las clases que lo piden


# --- Simbolizadores -------------------------------------------------------------------

def _css(nombre, valor):
    return f'<CssParameter name="{nombre}">{valor}</CssParameter>'


def linea(color, ancho, guiones=""):
    trazo = _css("stroke", color) + _css("stroke-width", ancho) + _css("stroke-linecap", "round")
    if guiones:
        trazo += _css("stroke-dasharray", guiones)
    return f"<LineSymbolizer><Stroke>{trazo}</Stroke></LineSymbolizer>"


def ferrocarril():
    """Clásico de vías: línea oscura con un guionado claro encima."""
    return linea("#414956", 3.4) + linea("#f2efe8", 1.6, "5 5")


def poligono(relleno, borde, opacidad=0.6, ancho=0.6):
    rell = _css("fill", relleno) + _css("fill-opacity", opacidad)
    trazo = _css("stroke", borde) + _css("stroke-width", ancho)
    return f"<PolygonSymbolizer><Fill>{rell}</Fill><Stroke>{trazo}</Stroke></PolygonSymbolizer>"


def trama(forma, color, paso=8):
    """Segunda pasada sobre el relleno. Un módulo en píxeles mantiene la trama legible al hacer zoom."""
    trazo = _css("stroke", color) + _css("stroke-width", 0.8)
    marca_sld = f"<Mark><WellKnownName>shape://{forma}</WellKnownName><Stroke>{trazo}</Stroke></Mark>"
    grafico = f"<GraphicFill><Graphic>{marca_sld}<Size>{paso}</Size></Graphic></GraphicFill>"
    return f"<PolygonSymbolizer><Fill>{grafico}</Fill></PolygonSymbolizer>"


def punto(forma, relleno, tamano=7, borde=1):
    """`borde` es el contorno blanco: más grueso en símbolos oscuros para que se lean en el modo oscuro."""
    marca = (
        f"<Mark><WellKnownName>{forma}</WellKnownName><Fill>{_css('fill', relleno)}</Fill>"
        f"<Stroke>{_css('stroke', BORDE_PUNTO)}{_css('stroke-width', borde)}</Stroke></Mark>"
    )
    return f"<PointSymbolizer><Graphic>{marca}<Size>{tamano}</Size></Graphic></PointSymbolizer>"


def texto(atributo, tamano=11, negrita=False):
    peso = "bold" if negrita else "normal"
    fuente = _css("font-family", "SansSerif") + _css("font-size", tamano) + _css("font-weight", peso)
    return (
        f"<TextSymbolizer><Label><ogc:PropertyName>{atributo}</ogc:PropertyName></Label>"
        f"<Font>{fuente}</Font>"
        "<LabelPlacement><PointPlacement><AnchorPoint><AnchorPointX>0.5</AnchorPointX>"
        "<AnchorPointY>0</AnchorPointY></AnchorPoint><Displacement><DisplacementX>0</DisplacementX>"
        "<DisplacementY>6</DisplacementY></Displacement></PointPlacement></LabelPlacement>"
        f"<Halo><Radius>1.5</Radius><Fill>{_css('fill', HALO)}</Fill></Halo>"
        f"<Fill>{_css('fill', TEXTO)}</Fill></TextSymbolizer>"
    )


# --- Capas clasificadas por atributo ----------------------------------------------------

CLASIFICADAS = {
    "red_vial": Estilo("Red vial", atributo="tipo", clases=[
        Clase("Camino de tierra (desde 1:1.000.000)", linea("#926e51", 1, "1 4"),
              ("Camino de Tierra, Camino sin Pavimentar de Transitavilidad Temporaria",), escala_max=1_000_000),
        Clase("Camino consolidado", linea("#b57a28", 1.7, "6 3"),
              ("Camino Consolidado, Camino sin Pavimentar de Transitavilidad Permanente",)),
        Clase("Camino pavimentado", linea("#ce691c", 2.2), ("Camino Pavimentado",)),
        Clase("Autopista", linea("#973c38", 4.5) + linea("#ffd58c", 1.6),
              ("Autopista con Camino Pavimentado Dual con Separador",)),
    ]),
    "vias_secundarias": Estilo("Vías secundarias", atributo="tipo", clases=[
        Clase("Huella o rodera (desde 1:500.000)", linea("#996641", 1.2, "4 3"),
              ("Huella, Rodera",), escala_max=500_000),
        Clase("Senda, picada u otra (desde 1:500.000)", linea("#785849", 1.1, "1 4"),
              resto=True, escala_max=500_000),
    ]),
    "localidades": Estilo("Localidades", atributo="tipo", etiqueta="nombre", clases=[
        Clase("Lugar, paraje o caserío (desde 1:1.000.000)", punto("circle", "#81746b", 5),
              ("Lugar o Paraje", "Caserío"), escala_max=1_000_000),
        Clase("Localidad, pueblo, colonia o barrio", punto("circle", "#74513c", 7),
              ("Localidad", "Pueblo", "Colonia", "Barrio", "Villa")),
        Clase("Ciudad o cabecera de departamento", punto("square", "#9e463b", 9) + texto("nombre", 11),
              ("Ciudad", "Cabecera de Partido o Departamento")),
        Clase("Capital", punto("star", "#8b2537", 14) + texto("nombre", 12, negrita=True),
              ("Capital de Provincia", "Capital de Nación")),
    ]),
    "curso_de_agua_hid": Estilo("Cursos de agua", atributo="régimen", clases=[
        Clase("Intermitente", linea(AGUA_CLARA, 1.3, "5 4"), ("Intermitente",)),
        Clase("Permanente", linea(AGUA, 1.7), ("Permanente",)),
    ]),
    "espejo_de_agua_hid": Estilo("Espejos de agua", atributo="tipo", clases=[
        Clase("Bañado", poligono(BANADO, "#4b8b7d", 0.4) + trama("horline", "#699e91", 9),
              ("Bañado Intermitente", "Bañado Perenne")),
        Clase("Estero", poligono("#64b9ad", "#357f78", 0.55), ("Estero",)),
        Clase("Laguna intermitente", poligono(AGUA_RELLENO, AGUA_CLARA, 0.5), ("Lago o Laguna Intermitente",)),
        Clase("Laguna permanente", poligono(AGUA_CLARA, AGUA, 0.75), ("Lago o Laguna Perenne",)),
        Clase("Otros (canales y cauces)", poligono(AGUA, AGUA, 0.75), resto=True),
    ]),
    "curvas_de_nivel": Estilo("Curvas de nivel", atributo="tipo", clases=[
        Clase("Intermedia (desde 1:500.000)", linea("#b9926f", 0.7), ("Intermedia",), escala_max=500_000),
        Clase("Directriz", linea("#866044", 1.4), ("Directriz",)),
    ]),
    "limite_politico_administrativo_lim": Estilo("Límites", atributo="tipo", clases=[
        Clase("Costa", linea("#59869a", 1.2), ("Costa",)),
        Clase("Límite provincial", linea("#766580", 1.5, "7 4"), ("Limite Provincial",)),
        Clase("Límite internacional", linea("#59455c", 2.3, "10 4 2 4"), ("Limite Internacional",)),
    ]),
    "puente_red_vial_puntos": Estilo("Puentes", atributo="tipo", clases=[
        Clase("Puente vehicular", punto(marca("puente"), "#455868", 15), ("Puentes Para toda Clase de Vehículos",)),
        Clase("Viaducto, túnel o colgante", punto(marca("tunel"), "#ab5729", 14), resto=True),
    ]),
}

# --- Capas con un símbolo propio según su tema -----------------------------------------

def _simple(titulo, simbolos):
    return Estilo(titulo, clases=[Clase(titulo, simbolos)])


SIMPLES = {
    # Límites y localidades
    # Límites con un halo blanco debajo: se leen sobre el fondo claro y sobre el oscuro.
    "pais_lim": _simple("País", linea("#ffffff", 3.4) + poligono("#ffffff", "#5d465f", 0, 1.8)),
    "provincias": _simple(
        "Provincias",
        linea("#ffffff", 2.8) + poligono("#ffffff", "#827587", 0, 1.2) + texto("provincia", 12, negrita=True),
    ),
    "ejido": _simple("Ejidos urbanos", poligono("#edbd90", "#ae704c", 0.43)),
    # Transporte
    "red_ferroviaria": _simple("Red ferroviaria", ferrocarril()),
    "edificios_ferroviarios": _simple("Edificios ferroviarios", punto(marca("tren"), "#414956", 15)),
    "estructuras_portuarias": _simple("Estructuras portuarias", punto(marca("ancla"), "#196587", 16)),
    "obra_portuaria": _simple("Obras portuarias", punto(marca("grua"), "#397781", 16)),
    "infraestructura_aeroportuaria_punto": _simple("Aeropuertos y aeródromos", punto(marca("avion"), "#594c92", 16)),
    "salvado_de_obstaculo": _simple("Salvado de obstáculos", punto(marca("bandera"), "#71564c", 12)),
    "senalizaciones": _simple("Señalizaciones", punto(marca("cartel"), "#9a5d19", 14)),
    "marcas_y_senales": _simple("Marcas y señales", punto(marca("baliza"), "#a75328", 13)),
    # Hidrografía
    "isla": _simple("Islas", poligono("#e4d7af", "#9a8b66", 0.62)),
    "infraestructura_hidro": _simple("Infraestructura hidráulica", punto(marca("gota"), AGUA, 13)),
    "muro_embalse": _simple("Muros de embalse", linea("#455b64", 3.5) + linea("#ccdce0", 1, "2 3")),
    # Relieve y suelos
    "puntos_de_alturas_topograficas": _simple("Puntos de altura", punto(marca("cumbre"), "#855b44", 12)),
    "puntos_del_terreno": _simple("Puntos del terreno", punto(marca("rombo"), "#87694b", 8)),
    "sue_congelado": _simple("Suelo congelado", poligono("#d2eaf3", "#78a3bc") + trama("times", "#9dc3d0", 10)),
    "sue_consolidado": _simple("Suelo consolidado", poligono("#bba392", "#846a5f")),
    "sue_costero": _simple("Suelo costero", poligono("#f0d49e", "#c0964c")),
    "sue_hidromorfologico": _simple("Suelo hidromórfico",
                                    poligono("#b0d6ce", "#5d9992") + trama("horline", "#7faea8")),
    "sue_no_consolidado": _simple("Suelo no consolidado", poligono("#eddfba", "#b79b62") + trama("dot", "#a98d5c")),
    # Vegetación
    "veg_arborea": _simple("Vegetación arbórea", poligono("#538b63", "#365f47", 0.65)),
    "veg_arbustiva": _simple("Vegetación arbustiva", poligono("#a8c485", "#748950") + trama("dot", "#738751", 9)),
    "veg_cultivos": _simple("Cultivos", poligono("#e2ce83", "#a88d4c") + trama("slash", "#b09b59", 9)),
    "veg_hidrofila": _simple("Vegetación hidrófila", poligono("#83bfad", "#4a8b78") + trama("vertline", "#65a38a", 9)),
    "veg_suelo_desnudo": _simple("Suelo desnudo", poligono("#d4b295", "#a17b60", 0.6)),
    # Edificios y servicios
    "edif_educacion": _simple("Educación", punto(marca("escuela"), "#464a93", 16)),
    "edificio_de_salud_ips": _simple("Salud", punto("cross", "#bd414a", 14)),
    "edificio_de_seguridad_ips": _simple("Seguridad", punto(marca("escudo"), "#305c92", 14)),
    "edificio_publico_ips": _simple("Edificios públicos", punto(marca("institucion"), "#4f6176", 16)),
    "edif_religiosos": _simple("Edificios religiosos", punto(marca("templo"), "#765a80", 14)),
    "edif_construcciones_turisticas": _simple("Construcciones turísticas", punto(marca("camara"), "#97537e", 14)),
    "edif_depor_y_esparcimiento": _simple("Deporte y esparcimiento", punto(marca("cancha"), "#23796e", 15)),
    "otras_edificaciones": _simple("Otras edificaciones", punto(marca("casa"), "#806557", 12)),
    # Energía y comunicaciones
    "complejo_de_energia_ene": _simple("Complejos de energía", punto(marca("rayo"), "#b76b0c", 15)),
    "lineas_de_conduccion_ene": _simple("Líneas de conducción eléctrica", linea("#b77817", 1.5, "8 3 1 3")),
    "obra_de_comunicacion": _simple("Obras de comunicación", punto(marca("antena"), "#82548f", 15)),
    # Actividades económicas
    "actividades_agropecuarias": _simple("Actividades agropecuarias", punto(marca("brote"), "#51814a", 15)),
    "actividades_economicas": _simple("Actividades económicas", punto(marca("fabrica"), "#3f7478", 15)),
}

ESTILOS = {**SIMPLES, **CLASIFICADAS}


# --- SLD ---------------------------------------------------------------------------------

def _igual(atributo, valor):
    return (
        f"<ogc:PropertyIsEqualTo><ogc:PropertyName>{atributo}</ogc:PropertyName>"
        f"<ogc:Literal>{escape(valor)}</ogc:Literal></ogc:PropertyIsEqualTo>"
    )


def _alguno(atributo, valores):
    comparaciones = "".join(_igual(atributo, valor) for valor in valores)
    return comparaciones if len(valores) == 1 else f"<ogc:Or>{comparaciones}</ogc:Or>"


def _filtro(estilo, clase):
    """Cada clase va en su FeatureTypeStyle, donde ElseFilter abarcaría todo: el resto se
    expresa como "ninguno de los valores de las otras clases"."""
    if clase.resto:
        otros = [valor for otra in estilo.clases if otra is not clase for valor in otra.valores]
        return f"<ogc:Filter><ogc:Not>{_alguno(estilo.atributo, otros)}</ogc:Not></ogc:Filter>"
    if clase.valores:
        return f"<ogc:Filter>{_alguno(estilo.atributo, clase.valores)}</ogc:Filter>"
    return ""


def _regla(estilo, clase):
    titulo = escape(clase.titulo)
    escala = f"<MaxScaleDenominator>{clase.escala_max}</MaxScaleDenominator>" if clase.escala_max else ""
    return f"<Rule><Name>{titulo}</Name><Title>{titulo}</Title>{_filtro(estilo, clase)}{escala}{clase.simbolos}</Rule>"


def sld(nombre, estilo):
    capas = "".join(f"<FeatureTypeStyle>{_regla(estilo, clase)}</FeatureTypeStyle>" for clase in estilo.clases)
    return (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<StyledLayerDescriptor version="1.0.0" xmlns="http://www.opengis.net/sld" '
        'xmlns:ogc="http://www.opengis.net/ogc" xmlns:xlink="http://www.w3.org/1999/xlink" '
        'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" '
        'xsi:schemaLocation="http://www.opengis.net/sld StyledLayerDescriptor.xsd">'
        f"<NamedLayer><Name>{nombre}</Name><UserStyle><Name>{nombre}</Name>"
        f"<Title>{escape(estilo.titulo)}</Title>{capas}</UserStyle></NamedLayer></StyledLayerDescriptor>"
    )
