import { useCallback, useEffect, useMemo, useRef, useState } from "react"
import { createPortal } from "react-dom"
import { useTheme } from "next-themes"
import { Layers, PanelLeftOpen } from "lucide-react"
import { AdminLayout } from "@/components/admin/admin-layout"
import { Button } from "@/components/ui/button"
import { ResizableHandle, ResizablePanel, ResizablePanelGroup } from "@/components/ui/resizable"
import { Kbd } from "@/components/ui/kbd"
import { Sheet, SheetContent, SheetHeader, SheetTitle, SheetTrigger } from "@/components/ui/sheet"
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip"
import { useDjangoMessages } from "@/lib/use-django-messages"
import { cn } from "@/lib/utils"
import { MarcoAsistente } from "./asistente/asistente-visor"
import { useMapaAsistente } from "./asistente/use-mapa-asistente"
import { CAPAS_INICIALES } from "./catalogo"
import { useConsulta } from "./herramientas/use-consulta"
import { useDibujo } from "./herramientas/use-dibujo"
import { useAtajos } from "./herramientas/use-atajos"
import { useMedicion } from "./herramientas/use-medicion"
import { estiloDibujo, estiloMedicion, estiloResaltado } from "./mapa/estilos"
import { duracion } from "./mapa/movimiento"
import { useCapasActivas } from "./mapa/use-capas-activas"
import { useEstadoMapa } from "./mapa/use-estado-mapa"
import { useGlobo } from "./mapa/use-globo"
import { useCapasWms, useCapaVectorial, useMapa } from "./mapa/use-mapa"
import { leerCapas } from "./ogc"
import type { Herramienta, TipoGeometria, VisorData } from "./types"
import { Atajos } from "./ui/atajos"
import { BarraHerramientas } from "./ui/barra-herramientas"
import { BuscadorElementos } from "./ui/buscador-elementos"
import { BarraEstado, ControlesZoom } from "./ui/controles-mapa"
import { DetalleElemento } from "./ui/detalle-elemento"
import { EstadoConsulta } from "./ui/estado-consulta"
import { GloboConsulta, type ElementoConCapa } from "./ui/globo-consulta"
import { PanelAgregar } from "./ui/panel-agregar"
import { PanelCapas, type EstadoCapas } from "./ui/panel-capas"
import { PanelMedicion } from "./ui/panel-medicion"
import { TablaAtributos } from "./ui/tabla-atributos"

const SIN_CAPAS: never[] = []

// El panel de capas de escritorio recuerda si quedó oculto (solo en este navegador).
const PANEL_CAPAS = "visor.panel-capas"
function leerPanelCapas() {
  try {
    return localStorage.getItem(PANEL_CAPAS) !== "oculto"
  } catch {
    return true
  }
}
function guardarPanelCapas(abierto: boolean) {
  try {
    localStorage.setItem(PANEL_CAPAS, abierto ? "abierto" : "oculto")
  } catch {
    // Sin almacenamiento, el panel vuelve a abrirse en la próxima visita.
  }
}

export function VisorPage({ data }: { data: VisorData }) {
  useDjangoMessages(data.messages)
  const { geoserver } = data
  const [estado, setEstado] = useState<EstadoCapas>({ tipo: "cargando" })
  const [herramienta, setHerramienta] = useState<Herramienta>("navegar")
  const [capaEditable, setCapaEditable] = useState("")
  const [tipoGeometria, setTipoGeometria] = useState<TipoGeometria>("Point")
  const [catalogoAbierto, setCatalogoAbierto] = useState(false)
  const [detalleId, setDetalleId] = useState<string | null>(null)
  // Resultado del buscador: queda marcado en el mapa aunque se cierre su panel de detalle.
  const [encontrado, setEncontrado] = useState<ElementoConCapa | null>(null)
  const [detalleEncontrado, setDetalleEncontrado] = useState(false)
  // Se actualiza después de dibujar: Esc con el panel abierto solo lo cierra y la marca sigue.
  const detalleEncontradoAbierto = useRef(false)
  useEffect(() => {
    detalleEncontradoAbierto.current = detalleEncontrado
  }, [detalleEncontrado])
  const [asistenteAbierto, setAsistenteAbierto] = useState(false)
  const [ayudaAbierta, setAyudaAbierta] = useState(false)
  const [capasAbiertas, setCapasAbiertas] = useState(leerPanelCapas)
  // Al ocultar o mostrar el panel, el foco pasa al botón que hace lo contrario.
  const botonMostrarCapas = useRef<HTMLButtonElement>(null)
  const panelLateral = useRef<HTMLElement>(null)
  const moverFoco = useRef(false)
  const alternarCapas = useCallback(() => {
    moverFoco.current = true
    setCapasAbiertas((abierto) => {
      guardarPanelCapas(!abierto)
      return !abierto
    })
  }, [])
  useEffect(() => {
    if (!moverFoco.current) return
    moverFoco.current = false
    if (capasAbiertas) panelLateral.current?.querySelector<HTMLButtonElement>("[aria-controls=panel-capas]")?.focus()
    else botonMostrarCapas.current?.focus()
  }, [capasAbiertas])

  const capas = estado.tipo === "listo" ? estado.capas : SIN_CAPAS
  const activas = useCapasActivas(capas)
  const editables = useMemo(() => capas.filter((capa) => capa.editable), [capas])
  const { reemplazar } = activas

  useEffect(() => {
    const control = new AbortController()
    leerCapas(geoserver.wmsUrl, data.capasEditables, control.signal)
      .then((resultado) => {
        setEstado({ tipo: "listo", capas: resultado })
        // Por defecto, la primera de GEOSERVER_CAPAS_EDITABLES que esté publicada.
        const publicadas = new Set(resultado.map((capa) => capa.nombre))
        setCapaEditable(data.capasEditables.find((nombre) => publicadas.has(nombre)) ?? "")
      })
      .catch(() => !control.signal.aborted && setEstado({ tipo: "error" }))
    return () => control.abort()
  }, [geoserver.wmsUrl, data.capasEditables])

  useEffect(() => {
    if (capas.length) reemplazar(CAPAS_INICIALES)
  }, [capas, reemplazar])

  // Mapa, capas y herramientas: cada una vive en su hook y comparte solo el mapa.
  const { contenedor, mapa, verExtensionInicial, encuadrar } = useMapa(data.extension)
  const refrescarCapa = useCapasWms(mapa, geoserver.wmsUrl, capas, activas.activas, activas.ocultas, activas.opacidades)
  const fuenteResaltado = useCapaVectorial(mapa, estiloResaltado, 10_000)
  const fuenteMedicion = useCapaVectorial(mapa, estiloMedicion, 10_001)
  const fuenteDibujo = useCapaVectorial(mapa, estiloDibujo, 10_002)
  const fuenteBusqueda = useCapaVectorial(mapa, estiloResaltado, 10_003)
  useEffect(() => {
    fuenteBusqueda?.clear()
    if (!encontrado || !activas.activas.includes(encontrado.capa)) return
    // Con halo, como un elemento seleccionado, para distinguirlo de las capas.
    encontrado.feature.set("seleccionado", true)
    fuenteBusqueda?.addFeature(encontrado.feature)
  }, [encontrado, fuenteBusqueda, activas.activas])
  const estadoMapa = useEstadoMapa(mapa)
  const consulta = useConsulta(mapa, herramienta, activas.visibles, geoserver, fuenteResaltado)
  // Una consulta nueva reemplaza la marca del buscador.
  useEffect(() => {
    if (consulta.consulta) setEncontrado(null)
  }, [consulta.consulta])
  const medicion = useMedicion(mapa, herramienta === "medir", fuenteMedicion)
  const dibujo = useDibujo(mapa, herramienta === "agregar", tipoGeometria, fuenteDibujo)

  // Resultados con su capa: el globo los recorre y el detalle busca por identificador.
  const elementos = useMemo<ElementoConCapa[]>(() => {
    const actual = consulta.consulta
    if (actual?.estado !== "listo") return []
    return actual.grupos.flatMap((grupo) => grupo.elementos.map((elemento) => ({ ...elemento, capaWms: grupo.capa })))
  }, [consulta.consulta])
  const resultado = consulta.consulta?.estado === "listo" ? consulta.consulta : null
  const conGlobo = resultado?.tipo === "punto" && elementos.length > 0
  const conTabla = resultado?.tipo === "rectangulo" && resultado.grupos.length > 0
  const indiceGlobo = Math.max(0, elementos.findIndex((elemento) => elemento.id === consulta.seleccion))
  const globo = useGlobo(mapa, conGlobo ? resultado.coordenada : undefined)

  // Los estilos propios leen los tokens del tema: al cambiar de tema se vuelve a dibujar.
  const { resolvedTheme } = useTheme()
  useEffect(() => mapa?.render(), [mapa, resolvedTheme])

  const { limpiar: limpiarConsulta } = consulta
  const cambiarHerramienta = useCallback(
    (siguiente: Herramienta) => {
      // Los resultados quedan al volver a Navegar; con otra herramienta se limpian.
      if (siguiente !== "navegar") limpiarConsulta()
      setHerramienta(siguiente)
      // Cambiar de herramienta o Esc quitan la marca del buscador (salvo que Esc cierre su panel).
      if (!detalleEncontradoAbierto.current) setEncontrado(null)
    },
    [limpiarConsulta],
  )

  useAtajos({
    herramienta: cambiarHerramienta,
    catalogo: useCallback(() => setCatalogoAbierto(true), []),
    asistente: useCallback(() => setAsistenteAbierto(true), []),
    ayuda: useCallback(() => setAyudaAbierta(true), []),
    capas: alternarCapas,
  })

  const asistente = useMapaAsistente({
    base: { mapa, capas, activas, medir: medicion.agregar },
    alta: {
      herramienta,
      cambiarHerramienta,
      setCapaEditable,
      setTipoGeometria,
      precargar: dibujo.precargar,
      enCurso: Boolean(dibujo.geometria || dibujo.trazo),
    },
    cerrarChat: () => setAsistenteAbierto(false),
  })

  const alGuardar = (capa: string) => {
    asistente.olvidarPropuesta()
    refrescarCapa(capa)
    activas.agregar(capa)
    if (activas.ocultas.has(capa)) activas.alternarVisible(capa)
    dibujo.descartar()
  }

  const panelCapas = (onOcultar?: () => void) => (
    <PanelCapas
      onOcultar={onOcultar}
      estado={estado}
      activas={activas}
      catalogoAbierto={catalogoAbierto}
      onCatalogo={setCatalogoAbierto}
      wmsUrl={geoserver.wmsUrl}
      consolaUrl={`${geoserver.url}/web/`}
      onTema={(tema) => tema.extension && encuadrar(tema.extension)}
      onAyuda={() => setAyudaAbierta(true)}
    />
  )

  const consultando = herramienta === "punto" || herramienta === "rectangulo"
  const panelHerramienta =
    herramienta === "medir" ? (
      <PanelMedicion {...medicion} onEliminar={medicion.eliminar} onLimpiar={medicion.limpiar} />
    ) : herramienta === "agregar" ? (
      <PanelAgregar
        capas={editables}
        capa={capaEditable}
        onCapa={setCapaEditable}
        tipo={tipoGeometria}
        onTipo={setTipoGeometria}
        geometria={dibujo.geometria}
        trazo={dibujo.trazo}
        onDescartar={dibujo.descartar}
        onGuardado={alGuardar}
        wfsUrl={geoserver.wfsUrl}
        transaccionUrl={data.transaccionUrl}
        deshacerUrl={data.deshacerUrl}
        onDeshecho={refrescarCapa}
        csrf={data.csrf}
        valoresIniciales={asistente.valoresIniciales}
      />
    ) : consultando && !conGlobo && !conTabla ? (
      <EstadoConsulta consulta={consulta.consulta} tipo={herramienta} capasConsultadas={activas.visibles.length} />
    ) : null

  return (
    <AdminLayout
      title="Visor"
      contentWidth="full"
      adminUrl={data.adminUrl}
      sidebarOpen={data.sidebarOpen}
      navigation={data.navigation}
      homeUrl={data.homeUrl}
      brandName={data.brandName}
      logoUrl={data.logoUrl}
      currentUrl={data.currentUrl}
      user={data.viewer}
      accountUrl={data.accountUrl}
      logoutUrl={data.logoutUrl}
      csrf={data.csrf}
    >
      <div className="flex min-h-0 flex-1">
        {capasAbiertas && (
          <aside
            ref={panelLateral}
            id="panel-capas"
            aria-label="Capas"
            className="hidden w-80 shrink-0 flex-col border-r bg-background md:flex"
          >
            {panelCapas(alternarCapas)}
          </aside>
        )}
        <div className="@container flex min-h-[60dvh] min-w-0 flex-1 flex-col md:min-h-0">
          {/* Mapa y tabla de atributos comparten el alto; la manija entre ambos cambia el reparto.
              El panel del mapa no se desmonta al abrir o cerrar la tabla, así OpenLayers conserva su vista. */}
          <ResizablePanelGroup orientation="vertical" className="min-h-0 flex-1">
            <ResizablePanel id="mapa" minSize="25%" className="flex min-h-0 flex-col">
              <MarcoAsistente
                abierto={asistenteAbierto}
                onCambiar={setAsistenteAbierto}
                config={data.asistente}
                csrf={data.csrf}
                contexto={asistente.contexto}
                hayDibujos={asistente.hayDibujos}
              >
                <div
                  ref={contenedor}
                  role="region"
                  aria-label="Mapa"
                  className={cn("absolute inset-0 bg-muted/40", herramienta !== "navegar" && "cursor-crosshair")}
                />
                <div className="absolute top-3 right-3 left-20 z-10 max-w-72">
                  <BuscadorElementos capas={capas} activas={activas.activas} url={geoserver.wfsUrl}
                    onElegir={(elemento) => {
                      consulta.limpiar()
                      if (activas.ocultas.has(elemento.capa)) activas.alternarVisible(elemento.capa)
                      setEncontrado(elemento)
                      setDetalleEncontrado(true)
                      const geometria = elemento.feature.getGeometry()
                      if (geometria && geometria.getExtent().every(Number.isFinite)) {
                        mapa?.getView().fit(geometria.getExtent(), { padding: [64, 64, 64, 64], maxZoom: 16, duration: duracion(400) })
                      }
                    }} />
                </div>
                {/* Si el mapa es bajo, los grupos de botones pasan a otra columna en vez de cortarse. */}
                <div className="pointer-events-none absolute top-3 bottom-22 left-3 flex flex-col flex-wrap content-start items-start gap-2 *:pointer-events-auto">
                  <Sheet>
                    <SheetTrigger render={<Button variant="outline" size="icon" className="shadow-lg md:hidden" aria-label="Capas" />}>
                      <Layers />
                    </SheetTrigger>
                    <SheetContent side="left" className="flex w-80 flex-col gap-0 p-0">
                      <SheetHeader>
                        <SheetTitle>Capas</SheetTitle>
                      </SheetHeader>
                      {panelCapas()}
                    </SheetContent>
                  </Sheet>
                  {!capasAbiertas && (
                    <Tooltip>
                      <TooltipTrigger
                        render={
                          <Button
                            ref={botonMostrarCapas}
                            variant="outline"
                            size="icon"
                            className="hidden shadow-lg md:inline-flex"
                            aria-label="Mostrar capas"
                            aria-keyshortcuts="L"
                            aria-controls="panel-capas"
                            aria-expanded={false}
                            onClick={alternarCapas}
                          />
                        }
                      >
                        <PanelLeftOpen />
                      </TooltipTrigger>
                      <TooltipContent side="right" className="flex items-center gap-2">
                        Mostrar capas <Kbd>L</Kbd>
                      </TooltipContent>
                    </Tooltip>
                  )}
                  <BarraHerramientas herramienta={herramienta} onCambiar={cambiarHerramienta} />
                  <ControlesZoom mapa={mapa} onInicio={verExtensionInicial} />
                </div>
                {panelHerramienta && (
                  <div className="pointer-events-none absolute inset-x-3 bottom-24 flex max-h-[45%] flex-col justify-end md:top-18 md:right-3 md:left-auto md:max-h-none md:justify-start">
                    {panelHerramienta}
                  </div>
                )}
                {/* Deja libre la esquina inferior derecha para el botón del asistente. */}
                <div className="absolute bottom-3 left-3 max-w-[calc(100%-6.25rem)]">
                  <BarraEstado estado={estadoMapa} />
                </div>
              </MarcoAsistente>
            </ResizablePanel>
            {conTabla && (
              <>
                <ResizableHandle withHandle aria-label="Cambiar el alto de la tabla de atributos" />
                <ResizablePanel id="tabla" defaultSize="40%" minSize="15%" maxSize="75%" className="flex min-h-0 flex-col">
                  <TablaAtributos
                    key={resultado.grupos.map((grupo) => grupo.capa.nombre).join()}
                    grupos={resultado.grupos}
                    seleccion={consulta.seleccion}
                    onSeleccionar={consulta.seleccionar}
                    onDetalle={setDetalleId}
                    onCerrar={consulta.limpiar}
                  />
                </ResizablePanel>
              </>
            )}
          </ResizablePanelGroup>
        </div>
      </div>
      {conGlobo &&
        createPortal(
          <GloboConsulta
            elementos={elementos}
            actual={indiceGlobo}
            onCambiar={(indice) => consulta.seleccionar(elementos[indice].id)}
            onVerTodo={() => setDetalleId(elementos[indiceGlobo].id)}
            onCerrar={consulta.limpiar}
          />,
          globo,
        )}
      <Atajos abierto={ayudaAbierta} onAbierto={setAyudaAbierta} />
      <DetalleElemento elemento={elementos.find((elemento) => elemento.id === detalleId) ?? null} onCerrar={() => setDetalleId(null)} />
      <DetalleElemento
        elemento={encontrado && detalleEncontrado && activas.activas.includes(encontrado.capa) ? encontrado : null}
        onCerrar={() => setDetalleEncontrado(false)}
      />
    </AdminLayout>
  )
}
