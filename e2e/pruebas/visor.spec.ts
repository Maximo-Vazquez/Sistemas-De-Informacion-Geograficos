import { execFileSync } from "node:child_process"
import { conSesion, expect, test } from "../fixtures/prueba"
import { raizProyecto } from "../utilidades/django"

// Necesita PostGIS y GeoServer con las capas cargadas (docker compose up -d postgis geoserver).
const GEOSERVER = process.env.GEOSERVER_URL ?? "http://localhost:8085/geoserver"
const NOMBRE_PRUEBA = "Prueba e2e del visor"

function consultarPostgis(sql: string) {
  return execFileSync(
    "docker",
    ["compose", "exec", "-T", "postgis", "psql", "-U", "sig_ign", "-d", "sig_ign", "-At", "-c", sql],
    { cwd: raizProyecto, encoding: "utf8" },
  ).trim()
}

// Relevamiento propio: una capa por tipo de geometría (ADR-0022).
const PROPIAS = ["elementos_relevados_punto", "elementos_relevados_linea", "elementos_relevados_poligono"]

function borrarElementosDePrueba(...tablas: string[]) {
  for (const tabla of tablas.length > 0 ? tablas : PROPIAS) {
    consultarPostgis(`DELETE FROM ${tabla} WHERE nombre = '${NOMBRE_PRUEBA}'`)
  }
}

const contarElementosDePrueba = (tabla: string) =>
  consultarPostgis(`SELECT count(*) FROM ${tabla} WHERE nombre = '${NOMBRE_PRUEBA}'`)

test.describe("Visor", () => {
  test.use(conSesion)

  test.beforeAll(async ({ request }) => {
    const respuesta = await request.get(`${GEOSERVER}/ign/wms?service=WMS&request=GetCapabilities`).catch(() => null)
    test.skip(!respuesta?.ok(), "GeoServer no está corriendo")
  })

  test.beforeEach(async ({ page }) => {
    await page.goto("/administracion/visor/")
    await expect(page.getByRole("button", { name: "Ocultar Provincias" })).toBeVisible()
  })

  test("suma capas desde el catálogo, con su leyenda, y las quita", async ({ page }) => {
    const lista = page.getByRole("list", { name: /Capas en el mapa/ })
    await page.getByRole("button", { name: "Agregar", exact: true }).click()
    const catalogo = page.getByRole("dialog", { name: "Agregar capas" })
    await catalogo.getByRole("combobox").fill("cursos")
    await catalogo.getByRole("option", { name: /Cursos de agua/ }).click()
    await page.keyboard.press("Escape")
    await lista.getByRole("button", { name: "Ocultar Cursos de agua" }).scrollIntoViewIfNeeded()
    const leyenda = lista.getByRole("list", { name: "Simbología de Cursos de agua" })
    await expect(leyenda.getByRole("listitem")).toHaveText(["Intermitente", "Permanente"])
    await expect(leyenda.locator("svg")).toHaveCount(2)
    await page.getByRole("button", { name: "Ocultar Cursos de agua" }).click()
    await expect(page.getByRole("button", { name: "Mostrar Cursos de agua" })).toBeVisible()
    await page.getByRole("button", { name: "Quitar Cursos de agua del mapa" }).click()
    await expect(lista.getByText("Cursos de agua")).toHaveCount(0)
  })

  test("los temas rápidos cambian las capas del mapa", async ({ page }) => {
    await page.getByRole("button", { name: "Hidrografía" }).click()
    await expect(page.getByRole("button", { name: "Ocultar Lagos, lagunas y bañados" })).toBeVisible()
    await expect(page.getByRole("button", { name: "Ocultar Red vial" })).toHaveCount(0)
  })

  test("busca una localidad activa y abre sus atributos", async ({ page }) => {
    await page.getByRole("button", { name: "Buscar elementos en capas activas" }).click()
    const buscador = page.getByRole("dialog", { name: "Buscar elementos", exact: true })
    await buscador.getByLabel("Capa", { exact: true }).selectOption("localidades")
    await buscador.getByLabel("Texto o número").fill("resistencia")
    await buscador.getByRole("button", { name: "Buscar", exact: true }).click()
    await buscador.getByRole("button", { name: /^Resistencia/ }).first().click()
    await expect(page.getByRole("heading", { name: "Atributos", exact: true })).toBeVisible()
    await expect(page.getByRole("heading", { name: "Ubicación", exact: true })).toBeVisible()
  })

  test("el tema Obra RN 11 acerca el mapa a la obra", async ({ page }) => {
    const escala = async () => Number((await page.getByLabel("Escala").innerText()).match(/1 : ([\d.]+)/)![1].replaceAll(".", ""))
    const antes = await escala()
    await page.getByRole("button", { name: "Obra RN 11" }).click()
    await expect.poll(escala).toBeLessThan(antes / 2)
  })

  test("el panel de capas se oculta para ver solo el mapa y se recuerda", async ({ page }) => {
    const mapa = page.getByRole("region", { name: "Mapa" })
    const panel = page.getByRole("complementary", { name: "Capas" })
    const ancho = async () => (await mapa.boundingBox())!.width
    const conPanel = await ancho()
    await page.getByRole("button", { name: "Ocultar capas" }).click()
    await expect(panel).toHaveCount(0)
    await expect.poll(ancho).toBeGreaterThan(conPanel + 200)
    const mostrar = page.getByRole("button", { name: "Mostrar capas" })
    await expect(mostrar).toBeFocused()

    // Queda oculto al volver a entrar, y la tecla L lo alterna.
    await page.reload()
    await expect(mostrar).toBeVisible()
    await expect(panel).toHaveCount(0)
    await page.keyboard.press("l")
    await expect(panel.getByRole("heading", { name: /Capas en el mapa/ })).toBeVisible()
    await expect(mostrar).toHaveCount(0)
    await page.keyboard.press("l")
    await expect(panel).toHaveCount(0)
    await mostrar.click()
    await expect(page.getByRole("button", { name: "Ocultar capas" })).toBeFocused()
  })

  test("los atajos de teclado: ? muestra la lista y G abre GeOS", async ({ page }) => {
    await page.keyboard.press("?")
    const ayuda = page.getByRole("dialog", { name: "Atajos de teclado" })
    await expect(ayuda.getByText("Abrir GeOS")).toBeVisible()
    await page.keyboard.press("Escape")
    await expect(ayuda).toHaveCount(0)
    await page.getByRole("button", { name: "todos los atajos" }).click()
    await expect(ayuda).toBeVisible()
    await page.keyboard.press("Escape")
    await page.keyboard.press("g")
    await expect(page.getByRole("region", { name: "GeOS", exact: true })).toBeVisible()
  })

  test("la consulta por punto muestra los atributos del elemento", async ({ page }) => {
    await page.getByRole("radio", { name: "Consultar punto" }).or(page.getByRole("button", { name: "Consultar punto" })).click()
    const mapa = page.getByRole("region", { name: "Mapa" })
    const caja = (await mapa.boundingBox())!
    await mapa.click({ position: { x: caja.width * 0.55, y: caja.height * 0.5 } })
    const globo = page.getByRole("dialog", { name: /^Detalle de/ })
    await expect(globo).toBeVisible()
    await globo.getByRole("button", { name: "Ver todos los datos" }).click()
    await expect(page.getByRole("heading", { name: "Atributos" })).toBeVisible()
  })

  test("la consulta por área lista elementos de varias capas", async ({ page }) => {
    await page.keyboard.press("r")
    const mapa = page.getByRole("region", { name: "Mapa" })
    const caja = (await mapa.boundingBox())!
    await page.mouse.move(caja.x + caja.width * 0.45, caja.y + caja.height * 0.4)
    await page.mouse.down()
    await page.mouse.move(caja.x + caja.width * 0.7, caja.y + caja.height * 0.65, { steps: 8 })
    await page.mouse.up()
    const tabla = page.getByRole("region", { name: "Tabla de atributos" })
    await expect(tabla.getByRole("tab", { name: /Localidades/ })).toBeVisible()
    await tabla.getByRole("tab", { name: /Localidades/ }).click()
    await tabla.getByRole("row").nth(1).getByRole("button").first().click()
    await expect(page.getByRole("heading", { name: "Ubicación" })).toBeVisible()
  })

  test("mide una distancia de varios tramos", async ({ page }) => {
    await page.keyboard.press("m")
    const mapa = page.getByRole("region", { name: "Mapa" })
    const caja = (await mapa.boundingBox())!
    await mapa.click({ position: { x: caja.width * 0.3, y: caja.height * 0.5 } })
    await mapa.click({ position: { x: caja.width * 0.5, y: caja.height * 0.5 } })
    await mapa.dblclick({ position: { x: caja.width * 0.6, y: caja.height * 0.6 } })
    const panel = page.getByRole("region", { name: "Medir distancia" })
    await expect(panel.getByText("Medición 1")).toBeVisible()
    await expect(panel.getByText(/\d km$/).first()).toBeVisible()
  })

  test("termina una línea y un polígono con el botón Terminar", async ({ page }) => {
    await page.keyboard.press("a")
    const panel = page.getByRole("region", { name: "Agregar elemento" })
    const mapa = page.getByRole("region", { name: "Mapa" })
    const caja = (await mapa.boundingBox())!
    // El panel ocupa la derecha del mapa: se marca en la parte izquierda, libre.
    const marcar = async (x: number, y: number) => {
      await mapa.click({ position: { x: caja.width * x, y: caja.height * y } })
      // Dos clics seguidos cuentan como doble clic y terminarían el trazo solo.
      await page.waitForTimeout(500)
    }
    const capa = panel.getByRole("combobox", { name: "Capa" })
    for (const [tipo, minimo, otro] of [["Línea", 2, "Polígono"], ["Polígono", 3, "Punto"]] as const) {
      await panel.getByRole("button", { name: tipo }).click()
      // La geometría elige la capa del relevamiento propio.
      await expect(capa).toHaveValue(tipo === "Línea" ? "elementos_relevados_linea" : "elementos_relevados_poligono")
      for (let punto = 1; punto <= minimo; punto++) {
        await expect(panel.getByRole("button", { name: "Terminar" })).toHaveCount(punto === 1 ? 0 : 1)
        await marcar(0.18 + punto * 0.07, 0.3 + (punto % 2) * 0.2)
        if (punto < minimo) {
          await expect(panel.getByText(`${punto} ${punto === 1 ? "punto marcado" : "puntos marcados"}`)).toBeVisible()
          await expect(panel.getByRole("button", { name: "Terminar" })).toBeDisabled()
        }
      }
      await expect(panel.getByText(`${minimo} puntos marcados`)).toBeVisible()
      // Con el elemento en curso no se puede cambiar de geometría ni de capa.
      await expect(panel.getByRole("button", { name: otro, exact: true })).toBeDisabled()
      await expect(capa).toBeDisabled()
      await panel.getByRole("button", { name: "Quitar último punto" }).click()
      await expect(panel.getByText(`${minimo - 1} ${minimo === 2 ? "punto marcado" : "puntos marcados"}`)).toBeVisible()
      await marcar(0.4, 0.7)
      await panel.getByRole("button", { name: "Terminar" }).click()
      await expect(panel.getByRole("button", { name: "Guardar elemento" })).toBeVisible()
      await expect(panel.getByRole("button", { name: otro, exact: true })).toBeDisabled()
      await expect(panel.getByText(/Terminá este elemento/)).toBeVisible()
      await panel.getByRole("button", { name: "Descartar" }).click()
      await expect(panel.getByRole("button", { name: otro, exact: true })).toBeEnabled()
      await expect(capa).toBeEnabled()
    }
  })

  test("una línea se guarda en la capa de líneas", async ({ page }) => {
    borrarElementosDePrueba()
    try {
      await page.keyboard.press("a")
      const panel = page.getByRole("region", { name: "Agregar elemento" })
      await panel.getByRole("button", { name: "Línea" }).click()
      const mapa = page.getByRole("region", { name: "Mapa" })
      const caja = (await mapa.boundingBox())!
      await mapa.click({ position: { x: caja.width * 0.25, y: caja.height * 0.4 } })
      await page.waitForTimeout(500)
      await mapa.click({ position: { x: caja.width * 0.4, y: caja.height * 0.6 } })
      await page.keyboard.press("Enter")
      await panel.getByRole("textbox", { name: "Nombre" }).fill(NOMBRE_PRUEBA)
      await panel.getByRole("button", { name: "Guardar elemento" }).click()
      await expect(page.getByText("Elemento guardado en Elementos relevados (líneas).")).toBeVisible()
      expect(PROPIAS.map(contarElementosDePrueba)).toEqual(["0", "1", "0"])
    } finally {
      borrarElementosDePrueba()
    }
  })

  test("agrega un punto con atributos a la capa editable", async ({ page }) => {
    borrarElementosDePrueba()
    try {
      await page.keyboard.press("a")
      const panel = page.getByRole("region", { name: "Agregar elemento" })
      await expect(panel.getByText("Dibujá el elemento en el mapa")).toBeVisible()
      const mapa = page.getByRole("region", { name: "Mapa" })
      const caja = (await mapa.boundingBox())!
      await mapa.click({ position: { x: caja.width * 0.6, y: caja.height * 0.55 } })
      await panel.getByRole("button", { name: "Guardar elemento" }).click()
      await expect(panel.getByText("Completá este campo.")).toBeVisible()
      await panel.getByRole("textbox", { name: "Nombre" }).fill(NOMBRE_PRUEBA)
      await panel.getByRole("textbox", { name: "Categoría" }).fill("Obra vial")
      await panel.getByRole("button", { name: "Guardar elemento" }).click()
      await expect(page.getByText("Elemento guardado en Elementos relevados (puntos).")).toBeVisible()
      await expect(page.getByRole("button", { name: "Ocultar Elementos relevados (puntos)" })).toBeVisible()
      // La capa propia no pide confirmación, y el aviso permite deshacer el alta.
      await expect(page.getByRole("alertdialog")).toHaveCount(0)
      expect(contarElementosDePrueba("elementos_relevados_punto")).toBe("1")
      await page.getByRole("button", { name: "Deshacer" }).click()
      await expect(page.getByText(`Se quitó «${NOMBRE_PRUEBA}» de Elementos relevados (puntos).`)).toBeVisible()
      expect(contarElementosDePrueba("elementos_relevados_punto")).toBe("0")
    } finally {
      borrarElementosDePrueba()
    }
  })

  // Solo si localidades está en GEOSERVER_CAPAS_EDITABLES (.env local; en CI no lo está).
  test("agrega una localidad a una capa del IGN habilitada", async ({ page }) => {
    await page.keyboard.press("a")
    const panel = page.getByRole("region", { name: "Agregar elemento" })
    const capa = panel.getByRole("combobox", { name: "Capa" })
    const habilitada = (await capa.count()) > 0 && (await capa.locator("option", { hasText: "Localidades" }).count()) > 0
    test.skip(!habilitada, "localidades no está habilitada para el alta")
    borrarElementosDePrueba("localidades")
    try {
      await capa.selectOption({ label: "Localidades" })
      await expect(panel.getByText("Esta capa solo admite elementos de tipo punto.")).toBeVisible()
      await expect(panel.getByRole("button", { name: "Línea" })).toBeDisabled()
      const mapa = page.getByRole("region", { name: "Mapa" })
      const caja = (await mapa.boundingBox())!
      await mapa.click({ position: { x: caja.width * 0.6, y: caja.height * 0.55 } })
      await expect(panel.getByRole("combobox", { name: "Tipo" })).toBeVisible()
      await expect(panel.getByRole("textbox", { name: /Igds/ })).toHaveCount(0)
      await panel.getByRole("textbox", { name: "Nombre" }).fill(NOMBRE_PRUEBA)
      await panel.getByRole("button", { name: "Guardar elemento" }).click()
      await expect(panel.getByText("Completá este campo.")).toBeVisible()
      await panel.getByRole("combobox", { name: "Tipo" }).selectOption("Localidad")
      await panel.getByRole("button", { name: "Guardar elemento" }).click()
      // Es una capa oficial del IGN: pide confirmación antes de guardar.
      const confirmacion = page.getByRole("alertdialog", { name: `¿Agregar «${NOMBRE_PRUEBA}» a Localidades?` })
      await confirmacion.getByRole("button", { name: "Agregar a Localidades" }).click()
      await expect(page.getByText(/Elemento guardado en Localidades/)).toBeVisible()
      const guardada = consultarPostgis(`SELECT tipo || ' ' || GeometryType(geom) FROM localidades WHERE nombre = '${NOMBRE_PRUEBA}'`)
      expect(guardada).toBe("Localidad MULTIPOINT")
    } finally {
      borrarElementosDePrueba("localidades")
    }
  })
})
