"""Herramientas espaciales y de alta. Las consultas a PostGIS se simulan."""

from unittest.mock import patch

from django.test import SimpleTestCase, override_settings

from . import herramientas
from .herramientas.espacial import etiquetas, leer_ruta
from .pedido import Pedido
from .prompts import instrucciones
from .selectors_espaciales import Filtro

PROPIAS = ["elementos_relevados_punto", "elementos_relevados_linea", "elementos_relevados_poligono"]
CAPAS = ["localidades", "edif_educacion", "curso_de_agua_hid", "red_vial", *PROPIAS]
PEDIDO = Pedido("hola", {capa: capa.replace("_", " ") for capa in CAPAS}, [])
RESISTENCIA = {"nombre": "Resistencia", "provincia": "Chaco", "lon": -58.99, "lat": -27.45}
PUNTO = '{"type":"Point","coordinates":[-59,-27]}'
AREA = {"area": PUNTO, "origen": PUNTO}
SELECTORES = "apps.asistente.selectors_espaciales."


def fila(**extra):
    base = {"atributos": {"nombre": "Escuela 1"}, "metros": 1234.0, "total": 1, "geojson": PUNTO}
    return {**base, "habitantes": None, "con_dato": 0, "conexion": PUNTO, "elementos": 1, **extra}


def ejecutar(herramienta, /, **argumentos):
    return herramientas.ejecutar(herramienta, argumentos, PEDIDO)


class RutaTests(SimpleTestCase):
    def test_distingue_rutas_nacionales_y_provinciales(self):
        casos = {"RN 16": ("16", "Nacional"), "11": ("11", "Nacional"), "rp90": ("90", "Provincial")}
        casos["Ruta provincial 4"] = ("4", "Provincial")
        for texto, esperado in casos.items():
            with self.subTest(texto=texto):
                self.assertEqual(leer_ruta(texto), esperado)

    def test_sin_numero_devuelve_el_motivo(self):
        resultado = ejecutar("largo_en_chaco", ruta="la principal")
        self.assertIn("número de la ruta", resultado.datos["error"])


class EtiquetasTests(SimpleTestCase):
    def test_rotula_una_vez_cada_nombre_y_omite_los_genericos(self):
        nombres = ["Río Negro", "Arroyo", "Río Negro", "Sin Nombre", "Río Tragadero"]
        filas = [fila(atributos={"nombre": nombre}) for nombre in nombres]
        self.assertEqual(etiquetas(filas), ["Río Negro", "", "", "", "Río Tragadero"])


@patch(SELECTORES + "tipo_de_capa", return_value="POINT")
class DistanciaTests(SimpleTestCase):
    @patch(SELECTORES + "area_de_influencia", return_value=AREA)
    @patch(SELECTORES + "elementos_en_radio")
    @patch(SELECTORES + "traza_de_ruta", return_value="0102")
    def test_area_de_una_ruta_suma_la_poblacion(self, traza, en_radio, _area, _tipo):
        localidad = {"nombre": "Puerto Tirol", "canthab": 7000}
        en_radio.return_value = [fila(atributos=localidad, habitantes=7000, con_dato=1)]
        resultado = ejecutar("elementos_a_distancia", capa="localidades", radio_km=10, ruta="RN 16")
        traza.assert_called_once_with("16", "Nacional")
        en_radio.assert_called_once_with("localidades", "0102", 10000.0, Filtro(True, ""))
        self.assertEqual(resultado.datos["poblacion"]["habitantes"], 7000)
        self.assertEqual(resultado.datos["mas_proximos"][0]["distancia_km"], 1.23)
        accion = resultado.acciones[0]
        self.assertEqual([trazo["rol"] for trazo in accion["trazos"]], ["area", "origen", "resultado"])

    def test_exige_un_solo_origen(self, _tipo):
        for origen in ({}, {"ruta": "RN 16", "lugar": "Resistencia"}):
            with self.subTest(origen=origen):
                resultado = ejecutar("elementos_a_distancia", capa="edif_educacion", radio_km=5, **origen)
                self.assertIn("solo una", resultado.datos["error"])

    def test_rechaza_radios_fuera_de_rango(self, _tipo):
        for radio in (0, 500, "cinco"):
            with self.subTest(radio=radio):
                resultado = ejecutar("elementos_a_distancia", capa="edif_educacion", radio_km=radio, ruta="RN 16")
                self.assertIn("radio", resultado.datos["error"])

    @patch(SELECTORES + "geojson_de", return_value=PUNTO)
    @patch(SELECTORES + "elementos_mas_cercanos", return_value=[fila()])
    @patch("apps.asistente.selectors.buscar_localidades", return_value=[RESISTENCIA])
    def test_mas_cercano_excluye_la_propia_localidad(self, _buscar, cercanos, _geojson, _tipo):
        resultado = ejecutar("mas_cercano", capa="localidades", lugar="Resistencia")
        _, origen, filtro, minimo, cantidad = cercanos.call_args.args
        self.assertEqual((origen, filtro, minimo, cantidad), ("SRID=4326;POINT(-58.99 -27.45)", Filtro(), 1.0, 1))
        self.assertEqual(resultado.datos["cercanos"], [{"nombre": "Escuela 1", "distancia_km": 1.23}])
        self.assertIn("conexion", [trazo["rol"] for trazo in resultado.acciones[0]["trazos"]])

    @patch(SELECTORES + "geojson_de", return_value=PUNTO)
    @patch(SELECTORES + "elementos_mas_cercanos")
    @patch(SELECTORES + "traza_de_ruta", return_value="0102")
    def test_filtra_por_tipo_y_se_lo_informa_al_modelo(self, _traza, cercanos, _geojson, _tipo):
        atributos = {"nombre": "Comisaría", "tipo": "Comisaría o Subcomisaria"}
        cercanos.return_value = [fila(atributos=atributos)]
        resultado = ejecutar("mas_cercano", capa="edif_educacion", ruta="RN 16", texto="comisaria")
        self.assertEqual(cercanos.call_args.args[2], Filtro(True, "comisaria"))
        self.assertEqual(resultado.datos["cercanos"][0]["tipo"], "Comisaría o Subcomisaria")

    @patch(SELECTORES + "elementos_en_radio", return_value=None)
    @patch(SELECTORES + "traza_de_ruta", return_value="0102")
    def test_si_la_base_no_responde_lo_informa(self, _traza, _en_radio, _tipo):
        resultado = ejecutar("elementos_a_distancia", capa="edif_educacion", radio_km=5, ruta="RN 16")
        self.assertIn("no responde", resultado.datos["error"])
        self.assertEqual(resultado.acciones, [])


class CrucesYLargoTests(SimpleTestCase):
    @patch(SELECTORES + "tipo_de_capa", return_value="POINT")
    def test_los_cruces_no_admiten_capas_de_puntos(self, _tipo):
        resultado = ejecutar("cruces_con_ruta", capa="edif_educacion", ruta="RN 11")
        self.assertIn("tipo de geometría", resultado.datos["error"])

    @patch(SELECTORES + "geojson_de", return_value=PUNTO)
    @patch(SELECTORES + "cruces_con_ruta")
    @patch(SELECTORES + "traza_de_ruta", return_value="0102")
    @patch(SELECTORES + "tipo_de_capa", return_value="LINE")
    def test_agrupa_los_cruces_por_nombre(self, _tipo, _traza, cruces, _geojson):
        rio = {"nombre": "Río Negro"}
        cruces.return_value = [fila(atributos=rio, total=2, elementos=1), fila(atributos=rio, total=2)]
        resultado = ejecutar("cruces_con_ruta", capa="curso_de_agua_hid", ruta="RN 11")
        self.assertEqual(resultado.datos["puntos_de_cruce"], 2)
        self.assertEqual(resultado.datos["cruces_por_nombre"], {"Río Negro": 2})

    @patch(SELECTORES + "largo_de_traza", return_value={"km": 172.3912, "geojson": PUNTO})
    @patch(SELECTORES + "traza_de_ruta", return_value="0102")
    def test_largo_de_una_ruta(self, _traza, _largo):
        resultado = ejecutar("largo_en_chaco", ruta="RN 11")
        self.assertEqual(resultado.datos["km_en_el_chaco"], 172.39)
        self.assertEqual(resultado.acciones[0]["tipo"], "dibujo")

    @patch(SELECTORES + "traza_de_ruta", return_value="")
    def test_ruta_que_no_pasa_por_el_chaco(self, _traza):
        self.assertIn("no figura", ejecutar("largo_en_chaco", ruta="RN 40").datos["error"])


@override_settings(GEOSERVER_CAPAS_EDITABLES=[*PROPIAS, "localidades"])
class AltaEnCapasDelIgnTests(SimpleTestCase):
    @patch(SELECTORES + "tipo_de_capa", return_value="POINT")
    def test_una_capa_del_ign_fija_su_geometria_y_avisa_lo_que_falta(self, _tipo):
        resultado = ejecutar("preparar_elemento", nombre="Paraje Nuevo", capa="localidades")
        accion = resultado.acciones[0]
        self.assertEqual((accion["capa"], accion["geometria"]), ("localidades", "Point"))
        self.assertIn("campos obligatorios", resultado.datos["falta"])

    @patch(SELECTORES + "tipo_de_capa", return_value="POINT")
    def test_rechaza_una_geometria_que_la_capa_no_admite(self, _tipo):
        resultado = ejecutar("preparar_elemento", nombre="x", capa="localidades", geometria="Polygon")
        self.assertIn("solo admite", resultado.datos["error"])
        self.assertEqual(resultado.acciones, [])

    def test_rechaza_capas_no_habilitadas(self):
        resultado = ejecutar("preparar_elemento", nombre="x", capa="red_vial")
        self.assertIn("elementos_relevados_poligono, localidades", resultado.datos["error"])

    def test_las_instrucciones_listan_las_capas_editables(self):
        editables = "elementos_relevados_punto, elementos_relevados_linea, elementos_relevados_poligono, localidades."
        self.assertIn(f"cargar un elemento: {editables}", instrucciones(PEDIDO))


def tipo_por_nombre(capa):
    return {"elementos_relevados_linea": "LINE", "elementos_relevados_poligono": "POLYGON"}.get(capa, "POINT")


@override_settings(GEOSERVER_CAPAS_EDITABLES=PROPIAS)
@patch(SELECTORES + "tipo_de_capa", side_effect=tipo_por_nombre)
class PrepararElementoTests(SimpleTestCase):
    def test_la_geometria_elige_la_capa_del_relevamiento_propio(self, _tipo):
        casos = [
            ({}, "elementos_relevados_punto"),
            ({"geometria": "LineString"}, "elementos_relevados_linea"),
            ({"geometria": "Polygon", "capa": "elementos_relevados_punto"}, "elementos_relevados_poligono"),
        ]
        for argumentos, capa in casos:
            with self.subTest(argumentos=argumentos):
                accion = ejecutar("preparar_elemento", nombre="Obra", **argumentos).acciones[0]
                self.assertEqual(accion["capa"], capa)

    @patch("apps.administracion.services.urllib.request.urlopen")
    @patch("apps.asistente.selectors.buscar_localidades", return_value=[RESISTENCIA])
    def test_prepara_sin_guardar_nada(self, _buscar, geoserver, _tipo):
        resultado = ejecutar("preparar_elemento", nombre=" Obra ", ubicaciones=[{"lugar": "Resistencia"}])
        accion = resultado.acciones[0]
        self.assertEqual(accion["puntos"], [[-58.99, -27.45]])
        self.assertEqual(accion["valores"], {"nombre": "Obra"})
        self.assertFalse(resultado.datos["guardado"])
        geoserver.assert_not_called()

    def test_sin_ubicacion_la_dibuja_la_persona(self, _tipo):
        resultado = ejecutar("preparar_elemento", nombre="Obra", geometria="Polygon")
        self.assertEqual(resultado.acciones[0]["puntos"], [])
        self.assertIn("dibuje", resultado.datos["falta"])

    def test_valida_nombre_coordenadas_y_vertices(self, _tipo):
        casos = [
            {"nombre": ""},
            {"nombre": "x", "ubicaciones": [{"lat": 200, "lon": 0}]},
            {"nombre": "x", "geometria": "LineString", "ubicaciones": [{"lat": -27, "lon": -59}]},
            {"nombre": "x", "geometria": "Circle"},
        ]
        for argumentos in casos:
            with self.subTest(argumentos=argumentos):
                resultado = ejecutar("preparar_elemento", **argumentos)
                self.assertIn("error", resultado.datos)
                self.assertEqual(resultado.acciones, [])
