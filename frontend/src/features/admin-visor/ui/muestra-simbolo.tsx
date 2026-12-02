import { useId } from "react"
import WKT from "ol/format/WKT"
import { Polygon } from "ol/geom"

// Propiedades cartográficas del estilo activo que GeoServer devuelve en GetLegendGraphic (JSON).
type Pintura = {
  fill?: string
  "fill-opacity"?: string
  stroke?: string
  "stroke-opacity"?: string
  "stroke-width"?: string
  "stroke-dasharray"?: string[] | string
  "stroke-linecap"?: "butt" | "round" | "square"
}
type Marca = Pintura & { mark?: string }
type Grafico = { size?: string; rotation?: string; opacity?: string; graphics?: Marca[] }
export type Simbolizador = {
  Point?: Grafico
  Line?: Pintura
  Polygon?: Pintura & { "graphic-fill"?: Grafico }
  Text?: object
}

const marcas: Record<string, string> = {
  circle: "M-8 0a8 8 0 1 0 16 0a8 8 0 1 0 -16 0",
  square: "M-8 -8h16v16h-16z",
  triangle: "M0 -8 8 7 -8 7Z",
  star: "M0 -8 2.4 -2.6 7.6 -2.5 3.7 1.4 4.7 6.5 0 4 -4.7 6.5 -3.7 1.4 -7.6 -2.5 -2.4 -2.6Z",
  cross: "M-3 -8H3V-3H8V3H3V8H-3V3H-8V-3H-3Z",
  x: "M-8 -5 -5 -8 0 -3 5 -8 8 -5 3 0 8 5 5 8 0 3 -5 8 -8 5 -3 0Z",
}
const lector = new WKT()

function trazado(nombre: string) {
  if (!nombre.startsWith("wkt://")) return marcas[nombre]
  try {
    const forma = lector.readGeometry(nombre.slice(6))
    if (!(forma instanceof Polygon)) return undefined
    return forma.getCoordinates().map((anillo) =>
      "M" + anillo.map(([x, y]) => `${x * 16} ${-y * 16}`).join("L") + "Z",
    ).join(" ")
  } catch {
    return undefined
  }
}

function pintura(simbolo: Pintura) {
  const guiones = simbolo["stroke-dasharray"]
  return {
    fill: simbolo.fill ?? "none",
    fillOpacity: simbolo["fill-opacity"],
    stroke: simbolo.stroke ?? "none",
    strokeOpacity: simbolo["stroke-opacity"],
    strokeWidth: simbolo["stroke-width"],
    strokeLinecap: simbolo["stroke-linecap"],
    strokeDasharray: Array.isArray(guiones) ? guiones.join(" ") : guiones,
  }
}

const tramas: Record<string, string> = {
  "shape://slash": "M0 10 10 0",
  "shape://backslash": "M0 0 10 10",
  "shape://horline": "M0 5H10",
  "shape://vertline": "M5 0V10",
  "shape://times": "M0 0 10 10M0 10 10 0",
}
const superficie = "M3 4H33V18H3Z"

function superficieTramada(grafico: Grafico, id: string) {
  const marca = grafico.graphics?.[0]
  if (!marca?.mark) return null
  const punto = marca.mark === "shape://dot"
  if (!punto && !tramas[marca.mark]) return null
  return <g opacity={grafico.opacity}>
    <defs>
      <pattern id={id} patternUnits="userSpaceOnUse" width={grafico.size} height={grafico.size} viewBox="0 0 10 10">
        {punto
          ? <circle cx="5" cy="5" r="1" fill={marca.fill ?? marca.stroke} />
          : <path d={tramas[marca.mark]} {...pintura(marca)} vectorEffect="non-scaling-stroke" />}
      </pattern>
    </defs>
    <path d={superficie} fill={`url(#${id})`} />
  </g>
}

function muestra(simbolo: Simbolizador, id: string) {
  if (simbolo.Line) return <path d="M3 15 13 15 22 7 33 7" {...pintura(simbolo.Line)} strokeLinejoin="round" />
  if (simbolo.Polygon) {
    const trama = simbolo.Polygon["graphic-fill"]
    return trama ? superficieTramada(trama, id) : <path d={superficie} {...pintura(simbolo.Polygon)} />
  }
  const grafico = simbolo.Point
  const marca = grafico?.graphics?.[0]
  const d = marca?.mark && trazado(marca.mark)
  if (!grafico || !marca || !d) return null
  const escala = Math.min(Number(grafico.size) || 6, 19) / 16
  return <path d={d} {...pintura(marca)} opacity={grafico.opacity} fillRule="evenodd" vectorEffect="non-scaling-stroke"
    transform={`translate(18 11) rotate(${Number(grafico.rotation) || 0}) scale(${escala})`} />
}

export function MuestraSimbolo({ simbolos }: { simbolos: Simbolizador[] }) {
  const id = useId()
  const muestras = simbolos.map((simbolo, i) => muestra(simbolo, `${id}-${i}`))
  if (!muestras.some(Boolean)) {
    return <span className="text-xs text-muted-foreground">{simbolos.some((s) => s.Text) ? "Rótulo" : "Sin muestra"}</span>
  }
  return (
    <svg aria-hidden="true" width="36" height="22" viewBox="0 0 36 22" className="shrink-0 rounded-sm bg-muted/50">
      {muestras.map((elemento, i) => <g key={i}>{elemento}</g>)}
    </svg>
  )
}
