import type { FeatureLike } from "ol/Feature"

// Colores para distinguir los resultados de una consulta: en el mapa (tokens del tema) y en el
// globo o la tabla (clases de Tailwind, escritas completas para que el compilador las incluya).
const TOKENS = ["chart-1", "chart-2", "chart-3", "chart-4", "chart-5"]
const FONDOS = ["bg-chart-1", "bg-chart-2", "bg-chart-3", "bg-chart-4", "bg-chart-5"]

export const indiceColor = (indice: number) => ((indice % TOKENS.length) + TOKENS.length) % TOKENS.length

export const tokenDeColor = (indice: number) => TOKENS[indiceColor(indice)]

export const fondoDeColor = (indice: number) => FONDOS[indiceColor(indice)]

// Índice que `useConsulta` guarda en cada elemento encontrado (propiedad "color").
export function colorDeFeature(feature: FeatureLike): number {
  const color = feature.get("color")
  return typeof color === "number" ? color : 0
}
