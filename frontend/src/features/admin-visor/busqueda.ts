import Feature from "ol/Feature"
import GeoJSON from "ol/format/GeoJSON"
import { describirCapa } from "./ogc"
import type { CapaWms, GrupoResultados } from "./types"

export const LIMITE_BUSQUEDA = 20
const formato = new GeoJSON({ dataProjection: "EPSG:3857", featureProjection: "EPSG:3857" })
const xml = (valor: string) => valor.replaceAll("&", "&amp;").replaceAll("<", "&lt;")
  .replaceAll(">", "&gt;").replaceAll('"', "&quot;").replaceAll("'", "&apos;")

// El filtro usa nombres del esquema, nunca expresiones SQL o CQL escritas por la persona.
export async function buscarEnCapa(url: string, capa: CapaWms, texto: string, signal: AbortSignal): Promise<GrupoResultados> {
  signal = AbortSignal.any([signal, AbortSignal.timeout(30_000)])
  const esquema = await describirCapa(url, capa.nombre, signal)
  const literal = xml("*" + texto.replace(/[!*?]/g, "!$&") + "*")
  const filtros = esquema.campos.flatMap((campo) => {
    const propiedad = `<ogc:PropertyName>${xml(campo.nombre)}</ogc:PropertyName>`
    if (campo.tipo === "texto") return [
      `<ogc:PropertyIsLike wildCard="*" singleChar="?" escapeChar="!" matchCase="false">${propiedad}<ogc:Literal>${literal}</ogc:Literal></ogc:PropertyIsLike>`,
    ]
    if ((campo.tipo === "numero" || campo.tipo === "entero") && /^[-+]?\d+(\.\d+)?$/.test(texto)) return [
      `<ogc:PropertyIsEqualTo>${propiedad}<ogc:Literal>${Number(texto)}</ogc:Literal></ogc:PropertyIsEqualTo>`,
    ]
    return []
  })
  if (!filtros.length) return { capa, elementos: [], total: 0 }
  const filtro = filtros.length > 1 ? `<ogc:Or>${filtros.join("")}</ogc:Or>` : filtros[0]
  const params = new URLSearchParams({
    service: "WFS", version: "1.1.0", request: "GetFeature", typeName: capa.nombre,
    outputFormat: "application/json", srsName: "EPSG:3857", maxFeatures: String(LIMITE_BUSQUEDA + 1),
    filter: `<ogc:Filter xmlns:ogc="http://www.opengis.net/ogc">${filtro}</ogc:Filter>`,
  })
  const respuesta = await fetch(url, {
    method: "POST", headers: { "Content-Type": "application/x-www-form-urlencoded" },
    body: params, signal,
  })
  if (!respuesta.ok) throw new Error(`GeoServer respondió ${respuesta.status}`)
  const datos = await respuesta.json()
  const features = formato.readFeatures(datos) as Feature[]
  return {
    capa,
    elementos: features.slice(0, LIMITE_BUSQUEDA).map((feature) => ({
      id: String(feature.getId()), capa: capa.nombre, feature,
    })),
    total: features.length,
  }
}

export async function buscarElementos(url: string, capas: CapaWms[], texto: string, signal: AbortSignal) {
  const grupos: GrupoResultados[] = []
  const fallos: string[] = []
  // Cuatro consultas simultáneas, incluso si se activa el catálogo completo.
  for (let inicio = 0; inicio < capas.length; inicio += 4) {
    signal.throwIfAborted()
    const lote = capas.slice(inicio, inicio + 4)
    const respuestas = await Promise.allSettled(lote.map((capa) => buscarEnCapa(url, capa, texto, signal)))
    signal.throwIfAborted()
    respuestas.forEach((respuesta, i) => {
      if (respuesta.status === "fulfilled") grupos.push(respuesta.value)
      else fallos.push(lote[i].titulo)
    })
  }
  return { grupos: grupos.filter((grupo) => grupo.elementos.length > 0), fallos }
}
