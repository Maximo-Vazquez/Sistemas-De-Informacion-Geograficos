import type { Page } from "@playwright/test"
import { conSesion, expect, test } from "../fixtures/prueba"

// DeepSeek no se llama: la respuesta del asistente se simula en el navegador.
// Necesita GeoServer con las capas cargadas, como visor.spec.ts.
const GEOSERVER = process.env.GEOSERVER_URL ?? "http://localhost:8085/geoserver"

const EVENTOS: [string, object][] = [
  ["estado", { mensaje: "Cambiando capas…" }],
  ["accion", { tipo: "capas", mostrar: ["curso_de_agua_hid"], ocultar: ["red_vial"], soloEstas: false }],
  ["accion", { tipo: "centrar", lon: -58.99, lat: -27.45, zoom: 12, etiqueta: "Resistencia (Chaco)" }],
  [
    "accion",
    { tipo: "medicion", puntos: [[-58.99, -27.45], [-60.44, -26.79]], metros: 162000, etiqueta: "Resistencia → Sáenz Peña" },
  ],
  [
    "accion",
    {
      tipo: "dibujo",
      etiqueta: "1 escuela a menos de 5 km",
      trazos: [{ rol: "resultado", geometria: { type: "Point", coordinates: [-59.0, -27.4] }, etiqueta: "Escuela" }],
    },
  ],
  ["texto", { delta: "Ahí están los cursos de agua." }],
  ["fin", { respuesta: "Ahí están los cursos de agua." }],
]

const PROPUESTA: [string, object][] = [
  [
    "accion",
    {
      tipo: "alta",
      capa: "elementos_relevados_punto",
      geometria: "Point",
      puntos: [[-58.99, -27.45]],
      valores: { nombre: "Obra propuesta", categoria: "Obra vial" },
    },
  ],
  ["fin", { respuesta: "Revisalo y guardalo." }],
]

// Responde el pedido del chat con eventos fijos y devuelve lo que envió el navegador.
async function simularAsistente(page: Page, eventos: [string, object][]) {
  const enviados: { mensaje: string; capas: { nombre: string }[]; activas: string[] }[] = []
  await page.route("**/administracion/visor/asistente/", async (ruta) => {
    enviados.push(ruta.request().postDataJSON())
    await ruta.fulfill({
      contentType: "text/event-stream",
      body: eventos.map(([evento, datos]) => `event: ${evento}\ndata: ${JSON.stringify(datos)}\n\n`).join(""),
    })
  })
  await page.goto("/administracion/visor/")
  await expect(page.getByRole("button", { name: "Ocultar Red vial" })).toBeVisible()
  await page.getByRole("button", { name: "GeOS", exact: true }).click()
  const panel = page.getByRole("region", { name: "GeOS", exact: true })
  return { panel, enviados }
}

test.describe("GeOS, el asistente del visor", () => {
  test.use(conSesion)

  test.beforeAll(async ({ request }) => {
    const respuesta = await request.get(`${GEOSERVER}/ign/wms?service=WMS&request=GetCapabilities`).catch(() => null)
    test.skip(!respuesta?.ok(), "GeoServer no está corriendo")
  })

  test("responde en el chat y aplica las acciones sobre el mapa", async ({ page }) => {
    const { panel, enviados } = await simularAsistente(page, EVENTOS)
    await panel.getByRole("textbox", { name: "Mensaje para GeOS" }).fill("Mostrame los ríos")
    await page.keyboard.press("Enter")

    await expect(panel.getByText("Ahí están los cursos de agua.")).toBeVisible()
    await expect(panel.getByText("Mapa centrado en Resistencia (Chaco)")).toBeVisible()
    await expect(panel.getByText("Medición en línea recta, Resistencia → Sáenz Peña: 162 km")).toBeVisible()
    await expect(page.getByRole("button", { name: "Ocultar Cursos de agua" })).toBeVisible()
    await expect(page.getByRole("button", { name: "Ocultar Red vial" })).toHaveCount(0)
    expect(enviados[0].mensaje).toBe("Mostrame los ríos")
    expect(enviados[0].activas).toContain("red_vial")
    expect(enviados[0].capas.length).toBeGreaterThan(40)

    await expect(panel.getByText("1 escuela a menos de 5 km")).toBeVisible()
    await panel.getByRole("button", { name: "Quitar resaltado" }).click()
    await expect(panel.getByRole("button", { name: "Quitar resaltado" })).toHaveCount(0)

    await panel.getByRole("button", { name: "Nueva conversación" }).click()
    await expect(panel.getByRole("button", { name: "Llevame a Resistencia" })).toBeVisible()

    // La medición del asistente queda en la herramienta "Medir distancia", donde se puede borrar.
    await panel.getByRole("button", { name: "Cerrar" }).click()
    await page.getByRole("region", { name: "Mapa" }).focus()
    await page.keyboard.press("m")
    const medicion = page.getByRole("region", { name: "Medir distancia" })
    await expect(medicion.getByText("Medición 1")).toBeVisible()
    await expect(medicion.getByText("162 km").first()).toBeVisible()
  })

  test("el chat se abre desde la esquina inferior derecha sin tapar el mapa", async ({ page }) => {
    const mapa = page.getByRole("region", { name: "Mapa" })
    const lanzador = page.getByRole("button", { name: "GeOS", exact: true })
    for (const [ancho, alto, acople] of [[1440, 800, "derecha"], [900, 700, "abajo"], [390, 780, "abajo"]] as const) {
      await page.setViewportSize({ width: ancho, height: alto })
      await page.goto("/administracion/visor/")
      await expect(lanzador).toBeVisible()
      const antes = (await mapa.boundingBox())!
      const boton = (await lanzador.boundingBox())!
      expect(antes.x + antes.width - (boton.x + boton.width)).toBeLessThanOrEqual(16)
      expect(antes.y + antes.height - (boton.y + boton.height)).toBeLessThanOrEqual(16)

      await lanzador.click()
      const panel = page.getByRole("region", { name: "GeOS", exact: true })
      await expect(panel).toBeVisible()
      await expect(lanzador).toHaveCount(0)
      const chat = (await panel.boundingBox())!
      const despues = (await mapa.boundingBox())!
      if (acople === "derecha") expect(despues.x + despues.width).toBeLessThanOrEqual(chat.x + 1)
      else expect(despues.y + despues.height).toBeLessThanOrEqual(chat.y + 1)

      // Con el mapa achicado, las herramientas siguen enteras dentro de él.
      for (const nombre of ["Navegar", "Agregar elemento", "Ver todo el Chaco"]) {
        const control = (await page.getByRole("button", { name: nombre }).boundingBox())!
        expect(control.y + control.height).toBeLessThanOrEqual(despues.y + despues.height)
      }

      // Esc cierra el chat y devuelve el foco al botón que lo abre.
      await panel.getByRole("button", { name: "Ampliar chat" }).click()
      await page.keyboard.press("Escape")
      await expect(panel).toHaveCount(0)
      await expect(lanzador).toBeFocused()
    }
  })

  test("un error se puede reintentar sin volver a escribir la pregunta", async ({ page }) => {
    let pedidos = 0
    await page.route("**/administracion/visor/asistente/", (ruta) => {
      pedidos++
      const eventos = pedidos === 1 ? [["error", { mensaje: "No hay conexión con DeepSeek." }]] : [["fin", { respuesta: "Ya respondí." }]]
      return ruta.fulfill({
        contentType: "text/event-stream",
        body: eventos.map(([evento, datos]) => `event: ${evento}
data: ${JSON.stringify(datos)}

`).join(""),
      })
    })
    await page.goto("/administracion/visor/")
    await expect(page.getByRole("button", { name: "Ocultar Red vial" })).toBeVisible()
    await page.getByRole("button", { name: "GeOS", exact: true }).click()
    const panel = page.getByRole("region", { name: "GeOS", exact: true })
    await panel.getByRole("textbox", { name: "Mensaje para GeOS" }).fill("¿Qué cruza la RN 11?")
    await page.keyboard.press("Enter")
    await expect(panel.getByText("No hay conexión con DeepSeek.")).toBeVisible()
    await panel.getByRole("button", { name: "Reintentar" }).click()
    await expect(panel.getByText("Ya respondí.")).toBeVisible()
    await expect(panel.getByText("No hay conexión con DeepSeek.")).toHaveCount(0)
    await expect(panel.getByText("¿Qué cruza la RN 11?")).toHaveCount(1)
    expect(pedidos).toBe(2)
  })

  test("deja un elemento cargado en el formulario sin guardarlo", async ({ page }) => {
    const transacciones: string[] = []
    page.on("request", (pedido) => pedido.url().includes("/visor/transaccion/") && transacciones.push(pedido.url()))
    const { panel } = await simularAsistente(page, PROPUESTA)
    await panel.getByRole("textbox", { name: "Mensaje para GeOS" }).fill("Cargá una obra en Resistencia")
    await page.keyboard.press("Enter")

    const formulario = page.getByRole("region", { name: "Agregar elemento" })
    await expect(formulario.getByRole("textbox", { name: "Nombre" })).toHaveValue("Obra propuesta")
    await expect(formulario.getByRole("textbox", { name: "Categoría" })).toHaveValue("Obra vial")
    await expect(formulario.getByRole("button", { name: "Guardar elemento" })).toBeEnabled()
    await expect(panel).toHaveCount(0)
    expect(transacciones).toEqual([])

    // Al descartar y salir de la herramienta, la propuesta no queda pegada en el próximo alta.
    await formulario.getByRole("button", { name: "Descartar" }).click()
    await page.getByRole("button", { name: "Navegar" }).click()
    await page.getByRole("button", { name: "Agregar elemento" }).click()
    await expect(formulario.getByText("Dibujá el elemento en el mapa para cargar sus datos.")).toBeVisible()
  })

  test("no reemplaza un elemento que se está relevando", async ({ page }) => {
    const { panel } = await simularAsistente(page, PROPUESTA)
    await panel.getByRole("button", { name: "Cerrar" }).click()
    await page.keyboard.press("a")
    const formulario = page.getByRole("region", { name: "Agregar elemento" })
    const mapa = page.getByRole("region", { name: "Mapa" })
    const caja = (await mapa.boundingBox())!
    await mapa.click({ position: { x: caja.width * 0.3, y: caja.height * 0.5 } })
    await formulario.getByRole("textbox", { name: "Nombre" }).fill("Mi punto")

    await page.getByRole("button", { name: "GeOS", exact: true }).click()
    await panel.getByRole("textbox", { name: "Mensaje para GeOS" }).fill("Cargá una obra en Resistencia")
    await page.keyboard.press("Enter")
    await expect(panel.getByText(/No se preparó «Obra propuesta»: hay un elemento sin terminar/)).toBeVisible()
    await expect(formulario.getByRole("textbox", { name: "Nombre" })).toHaveValue("Mi punto")
  })
})
