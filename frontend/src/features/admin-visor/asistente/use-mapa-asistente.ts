import { useCallback, useEffect, useState } from "react"
import Feature from "ol/Feature"
import GeoJSON from "ol/format/GeoJSON"
import { LineString, Point, Polygon, type Geometry } from "ol/geom"
import { fromLonLat } from "ol/proj"
import { toast } from "sonner"
import { estiloAnalisis } from "../mapa/estilos"
import { useCapaVectorial } from "../mapa/use-mapa"
import type { Herramienta, TipoGeometria } from "../types"
import { encuadrar, type ContextoMapa } from "./acciones"
import type { Propuesta, Punto, Trazo } from "./types"

const geojson = new GeoJSON({ dataProjection: "EPSG:4326", featureProjection: "EPSG:3857" })

function armarGeometria(tipo: TipoGeometria, puntos: Punto[]): Geometry {
  const proyectados = puntos.map((punto) => fromLonLat(punto))
  if (tipo === "Point") return new Point(proyectados[0])
  if (tipo === "LineString") return new LineString(proyectados)
  return new Polygon([[...proyectados, proyectados[0]]])
}

type Alta = {
  herramienta: Herramienta
  cambiarHerramienta: (herramienta: Herramienta) => void
  setCapaEditable: (capa: string) => void
  setTipoGeometria: (tipo: TipoGeometria) => void
  precargar: (geometria: Geometry) => void
  // Hay un elemento dibujado o a medio trazar que todavía no se guardó ni se descartó.
  enCurso: boolean
}

// Lo que el asistente puede hacer sobre el visor: resaltar análisis en su propia capa y dejar un
// elemento nuevo cargado en la herramienta "Agregar elemento".
export function useMapaAsistente({
  base,
  alta,
  cerrarChat,
}: {
  base: Pick<ContextoMapa, "mapa" | "capas" | "activas" | "medir">
  alta: Alta
  cerrarChat: () => void
}) {
  const fuente = useCapaVectorial(base.mapa, estiloAnalisis, 9_999)
  const [hayDibujos, setHayDibujos] = useState(false)
  const [valoresIniciales, setValoresIniciales] = useState<Record<string, string>>()

  // La propuesta dura lo que dure la herramienta: al salir, el formulario vuelve a empezar vacío.
  const { herramienta } = alta
  useEffect(() => {
    if (herramienta !== "agregar") setValoresIniciales(undefined)
  }, [herramienta])

  const dibujar = useCallback(
    (trazos: Trazo[]) => {
      if (trazos.length === 0) return null
      for (const { geometria, rol, etiqueta } of trazos) {
        fuente.addFeature(new Feature({ geometry: geojson.readGeometry(geometria), rol, etiqueta }))
      }
      setHayDibujos(true)
      return fuente.getExtent() ?? null
    },
    [fuente],
  )

  const limpiarDibujos = useCallback(() => {
    fuente.clear()
    setHayDibujos(false)
  }, [fuente])

  const preparar = ({ capa, geometria, puntos, valores }: Propuesta) => {
    // Un elemento por vez: el que está en curso se termina antes de relevar otro (ADR-0022).
    if (alta.enCurso) {
      return `No se preparó «${valores.nombre}»: hay un elemento sin terminar en Agregar elemento. Guardalo o descartalo primero.`
    }
    alta.cambiarHerramienta("agregar")
    alta.setCapaEditable(capa)
    alta.setTipoGeometria(geometria)
    setValoresIniciales(valores)
    if (puntos.length > 0) {
      const propuesta = armarGeometria(geometria, puntos)
      alta.precargar(propuesta)
      encuadrar(base.mapa, propuesta.getExtent())
    }
    // El formulario queda a la derecha, donde está el chat: se cierra para poder revisarlo.
    cerrarChat()
    // Arriba, para no tapar el botón de guardar.
    toast.info(
      puntos.length > 0
        ? "Elemento preparado. Revisá los datos y apretá Guardar elemento."
        : "Dibujá el elemento en el mapa, revisá los datos y guardalo.",
      { position: "top-center" },
    )
    return `Elemento preparado: ${valores.nombre}. Falta guardarlo.`
  }

  const contexto: ContextoMapa = { ...base, dibujar, limpiarDibujos, preparar }
  const olvidarPropuesta = useCallback(() => setValoresIniciales(undefined), [])

  return { contexto, hayDibujos, valoresIniciales, olvidarPropuesta }
}
