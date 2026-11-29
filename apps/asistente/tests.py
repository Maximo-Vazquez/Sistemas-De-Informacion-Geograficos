import json
from types import SimpleNamespace
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase, override_settings
from django.urls import reverse

from . import herramientas, historial
from .herramientas.medir_distancia import distancia_en_metros
from .pedido import Pedido, PedidoInvalido, leer_pedido
from .services import MAX_VUELTAS

CAPAS = [{"nombre": "red_vial", "titulo": "Red vial"}, {"nombre": "localidades", "titulo": "Localidades"}]
PEDIDO = Pedido("hola", {capa["nombre"]: capa["titulo"] for capa in CAPAS}, [])
RESISTENCIA = {"nombre": "Resistencia", "provincia": "Chaco", "lon": -58.98, "lat": -27.45, "habitantes": 274490}


def fragmento(texto=None, llamada=None, fin=None):
    delta = SimpleNamespace(content=texto, tool_calls=[llamada] if llamada else None)
    return SimpleNamespace(choices=[SimpleNamespace(delta=delta, finish_reason=fin)])


def llamada(nombre, argumentos, id_="c1"):
    funcion = SimpleNamespace(name=nombre, arguments=argumentos)
    return SimpleNamespace(index=0, id=id_, function=funcion)


class ClienteFalso:
    """Devuelve una respuesta en streaming preparada por cada pedido."""

    def __init__(self, *turnos):
        self.turnos = list(turnos)
        self.pedidos = []
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self.create))

    def create(self, **parametros):
        self.pedidos.append({**parametros, "messages": list(parametros["messages"])})
        return iter(self.turnos.pop(0) if len(self.turnos) > 1 else self.turnos[0])


class PedidoTests(SimpleTestCase):
    def test_descarta_capas_con_nombre_invalido_y_activas_desconocidas(self):
        capas = [*CAPAS, {"nombre": "x; DROP TABLE y", "titulo": "mal"}]
        cuerpo = json.dumps({"mensaje": " hola ", "capas": capas, "activas": ["red_vial", "otra"]}).encode()
        pedido = leer_pedido(cuerpo)
        self.assertEqual(pedido.mensaje, "hola")
        self.assertEqual(set(pedido.capas), {"red_vial", "localidades"})
        self.assertEqual(pedido.activas, ["red_vial"])

    def test_rechaza_cuerpos_invalidos(self):
        for cuerpo in (b"no-json", b"[]", b'{"mensaje": " "}', json.dumps({"mensaje": "a" * 1001}).encode()):
            with self.subTest(cuerpo=cuerpo[:20]), self.assertRaises(PedidoInvalido):
                leer_pedido(cuerpo)


class HerramientasTests(SimpleTestCase):
    def test_activar_capas_envia_la_accion_al_mapa(self):
        resultado = herramientas.ejecutar("activar_capas", {"mostrar": ["red_vial"], "solo_estas": True}, PEDIDO)
        self.assertEqual(
            resultado.acciones, [{"tipo": "capas", "mostrar": ["red_vial"], "ocultar": [], "soloEstas": True}]
        )

    def test_activar_capas_rechaza_capas_inexistentes(self):
        resultado = herramientas.ejecutar("activar_capas", {"mostrar": ["rios"]}, PEDIDO)
        self.assertIn("error", resultado.datos)
        self.assertEqual(resultado.acciones, [])

    @patch("apps.asistente.selectors.buscar_localidades", return_value=[RESISTENCIA])
    def test_ir_a_lugar_centra_en_la_primera_coincidencia(self, buscar):
        resultado = herramientas.ejecutar("ir_a_lugar", {"nombre": "Resistencia"}, PEDIDO)
        buscar.assert_called_once_with("Resistencia", "Chaco")
        self.assertEqual(resultado.acciones[0]["tipo"], "centrar")
        self.assertEqual(resultado.acciones[0]["lon"], -58.98)

    @patch("apps.asistente.herramientas.analisis_rn11.analisis_rn11", return_value=None)
    def test_sin_analisis_informa_el_error(self, _analisis):
        resultado = herramientas.ejecutar("analisis_rn11", {"seccion": "resumen"}, PEDIDO)
        self.assertIn("error", resultado.datos)

    @patch("apps.asistente.selectors.columnas_de_capa")
    def test_consultar_no_toca_la_base_con_capas_fuera_del_catalogo(self, columnas):
        resultado = herramientas.ejecutar("consultar_elementos", {"capa": "auth_user"}, PEDIDO)
        self.assertIn("error", resultado.datos)
        columnas.assert_not_called()

    @patch("apps.asistente.selectors.columnas_de_capa", return_value={"gid", "nombre", "geom"})
    @patch("apps.asistente.selectors.buscar_elementos")
    def test_consultar_filtra_atributos_tecnicos_y_limita(self, buscar, _columnas):
        atributos = {"gid": 1, "nombre": "RN 11", "igds_type": 3, "tipo": ""}
        buscar.return_value = [{"atributos": atributos, "total": 1, "lon": -59.0, "lat": -27.0}]
        resultado = herramientas.ejecutar("consultar_elementos", {"capa": "red_vial", "limite": 500}, PEDIDO)
        buscar.assert_called_once_with("red_vial", "", False, 20)
        self.assertEqual(resultado.datos["elementos"], [{"nombre": "RN 11"}])
        self.assertEqual([accion["tipo"] for accion in resultado.acciones], ["capas", "centrar"])

    def test_una_herramienta_desconocida_devuelve_error(self):
        self.assertIn("error", herramientas.ejecutar("borrar_todo", {}, PEDIDO).datos)


SAENZ_PENA = {"nombre": "Presidencia Roque Sáenz Peña", "provincia": "Chaco", "lon": -60.447, "lat": -26.789}


class MedirDistanciaTests(SimpleTestCase):
    def _medir(self, *nombres):
        lugares = [{"nombre": nombre} for nombre in nombres]
        return herramientas.ejecutar("medir_distancia", {"lugares": lugares}, PEDIDO)

    def test_un_grado_de_latitud_mide_lo_mismo_que_en_el_visor(self):
        metros = distancia_en_metros({"lon": -59.0, "lat": -27.0}, {"lon": -59.0, "lat": -26.0})
        self.assertAlmostEqual(metros, 111195.08, delta=0.1)

    @patch("apps.asistente.selectors.buscar_localidades", side_effect=[[RESISTENCIA], [SAENZ_PENA]])
    def test_dibuja_la_medicion_y_devuelve_los_kilometros(self, _buscar):
        resultado = self._medir("Resistencia", "Sáenz Peña")
        accion = resultado.acciones[0]
        self.assertEqual(accion["tipo"], "medicion")
        self.assertEqual(accion["puntos"], [[-58.98, -27.45], [-60.447, -26.789]])
        self.assertEqual(resultado.datos["total_km"], round(accion["metros"] / 1000, 2))
        self.assertTrue(150 < resultado.datos["total_km"] < 180)
        self.assertEqual(resultado.datos["tipo_de_distancia"], "línea recta")

    @patch("apps.asistente.selectors.buscar_localidades", return_value=[])
    def test_un_lugar_desconocido_no_dibuja_nada(self, _buscar):
        resultado = self._medir("Atlántida", "Resistencia")
        self.assertIn("Atlántida", resultado.datos["error"])
        self.assertEqual(resultado.acciones, [])

    @patch("apps.asistente.selectors.buscar_localidades", return_value=[RESISTENCIA])
    def test_rechaza_medir_un_punto_contra_si_mismo(self, _buscar):
        self.assertIn("error", self._medir("Resistencia", "Resistencia").datos)

    def test_exige_entre_dos_y_seis_lugares(self):
        for nombres in (["Resistencia"], ["a"] * 7):
            with self.subTest(cantidad=len(nombres)):
                self.assertIn("error", self._medir(*nombres).datos)


class ChatSinClaveTests(TestCase):
    url = reverse("asistente:mensaje")

    def test_sin_sesion_redirige_al_login(self):
        self.assertEqual(self.client.post(self.url).status_code, 302)

    def test_sin_clave_avisa_que_falta_configurarla(self):
        self.client.force_login(get_user_model().objects.create_user("ana", "ana@example.com"))
        respuesta = self.client.post(self.url, "{}", content_type="application/json")
        self.assertEqual(respuesta.status_code, 503)


@override_settings(DEEPSEEK_API_KEY="clave-de-prueba")
class ChatTests(TestCase):
    url = reverse("asistente:mensaje")

    def setUp(self):
        self.client.force_login(get_user_model().objects.create_user("ana", "ana@example.com"))

    def _preguntar(self, cliente, mensaje="Mostrame las rutas"):
        with patch("apps.asistente.proveedor.crear_cliente", return_value=cliente):
            respuesta = self.client.post(
                self.url, json.dumps({"mensaje": mensaje, "capas": CAPAS}), content_type="application/json"
            )
            cuerpo = b"".join(respuesta.streaming_content).decode()
        eventos = []
        for bloque in cuerpo.strip().split("\n\n"):
            nombre, datos = bloque.split("\n")
            eventos.append((nombre.removeprefix("event: "), json.loads(datos.removeprefix("data: "))))
        return eventos

    def test_get_no_esta_permitido(self):
        self.assertEqual(self.client.get(self.url).status_code, 405)

    def test_mensaje_vacio_es_invalido(self):
        respuesta = self.client.post(self.url, "{}", content_type="application/json")
        self.assertEqual(respuesta.status_code, 400)

    def test_ejecuta_la_herramienta_y_transmite_la_respuesta(self):
        pide = [
            fragmento(llamada=llamada("activar_capas", '{"mostrar": ')),
            fragmento(llamada=llamada("", '["red_vial"]}', id_=None), fin="tool_calls"),
        ]
        cierra = [fragmento("Encendí la "), fragmento("red vial.", fin="stop")]
        cliente = ClienteFalso(pide, cierra)
        eventos = self._preguntar(cliente)
        acciones = [datos for nombre, datos in eventos if nombre == "accion"]
        self.assertEqual(acciones[0]["mostrar"], ["red_vial"])
        self.assertEqual(eventos[-1], ("fin", {"respuesta": "Encendí la red vial."}))
        # La segunda vuelta recibe el resultado de la herramienta.
        self.assertEqual(cliente.pedidos[1]["messages"][-1]["role"], "tool")
        self.assertEqual(historial.leer(self.client.session)[0]["asistente"], "Encendí la red vial.")

    def test_la_ultima_vuelta_va_sin_herramientas(self):
        insiste = [fragmento(llamada=llamada("activar_capas", '{"mostrar": ["red_vial"]}'), fin="tool_calls")]
        cliente = ClienteFalso(insiste)
        eventos = self._preguntar(cliente)
        self.assertEqual(len(cliente.pedidos), MAX_VUELTAS)
        self.assertNotIn("tools", cliente.pedidos[-1])
        self.assertEqual(eventos[-1][0], "fin")

    def test_un_fallo_del_proveedor_llega_como_error_y_no_se_guarda(self):
        cortada = [fragmento(llamada=llamada("activar_capas", "{"), fin="length")]
        with self.assertLogs("apps.asistente.services", level="ERROR"):
            eventos = self._preguntar(ClienteFalso(cortada))
        self.assertEqual(eventos[-1][0], "error")
        self.assertEqual(historial.leer(self.client.session), [])

    def test_reiniciar_borra_la_conversacion(self):
        self._preguntar(ClienteFalso([fragmento("Hola.", fin="stop")]))
        self.client.post(reverse("asistente:reiniciar"))
        self.assertEqual(historial.leer(self.client.session), [])

    def test_el_visor_informa_si_hay_clave_sin_exponerla(self):
        respuesta = self.client.get(reverse("administracion:visor"))
        self.assertTrue(respuesta.context["visor_app"]["asistente"]["disponible"])
        self.assertNotIn("clave-de-prueba", respuesta.content.decode())
