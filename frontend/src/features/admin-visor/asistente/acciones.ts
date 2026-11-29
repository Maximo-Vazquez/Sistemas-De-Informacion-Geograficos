import type OlMap from "ol/Map"
import type { Extent } from "ol/extent"
import { fromLonLat } from "ol/proj"
import { formatearDistancia } from "../herramientas/use-medicion"
import type { useCapasActivas } from "../mapa/use-capas-activas"
import type { CapaWms } from "../types"
import type { AccionMapa, Propuesta, Punto, Trazo } from "./types"

export type ContextoMapa = {
  mapa: OlMap | null
  capas: CapaWms[]
  activas: ReturnType<typeof useCapasActivas>
  medir: (puntos: Punto[], metros: number) => Extent
  // Resalta los resultados de un análisis; devuelve su extensión, o null si no había geometrías.
  dibujar: (trazos: Trazo[]) => Extent | null
  limpiarDibujos: () => void
  preparar: (propuesta: Propuesta) => void
}

type AccionCapas = Extract<AccionMapa, { tipo: "capas" }>

function cambiarCapas({ mostrar, ocultar, soloEstas }: AccionCapas, { activas }: ContextoMapa) {
  if (soloEstas) activas.reemplazar([])
  else ocultar.forEach(activas.quitar)
  for (const nombre of new Set(mostrar)) {
    activas.agregar(nombre)
    // `reemplazar` ya deja todas visibles; si no, una capa con el ojo cerrado se vuelve a mostrar.
    if (!soloEstas && activas.ocultas.has(nombre)) activas.alternarVisible(nombre)
  }
}

export function encuadrar(mapa: OlMap | null, extension: Extent) {
  // El chat tapa la derecha del mapa: si hay ancho suficiente, se le deja ese lugar libre.
  const derecha = (mapa?.getSize()?.[0] ?? 0) >= 640 ? 400 : 60
  mapa?.getView().fit(extension, { padding: [80, derecha, 80, 100], maxZoom: 13, duration: 600 })
}

// Aplica sobre el mapa lo que pidió el asistente y devuelve la frase que lo describe en el chat.
export function aplicarAccion(accion: AccionMapa, contexto: ContextoMapa): string {
  if (accion.tipo === "centrar") {
    contexto.mapa?.getView().animate({ center: fromLonLat([accion.lon, accion.lat]), zoom: accion.zoom, duration: 600 })
    return `Mapa centrado en ${accion.etiqueta}`
  }
  if (accion.tipo === "medicion") {
    encuadrar(contexto.mapa, contexto.medir(accion.puntos, accion.metros))
    return `Medición en línea recta, ${accion.etiqueta}: ${formatearDistancia(accion.metros)}`
  }
  if (accion.tipo === "dibujo") {
    const extension = contexto.dibujar(accion.trazos)
    if (extension) encuadrar(contexto.mapa, extension)
    return accion.etiqueta
  }
  if (accion.tipo === "alta") {
    contexto.preparar(accion)
    return `Elemento preparado: ${accion.valores.nombre}. Falta guardarlo.`
  }
  cambiarCapas(accion, contexto)
  const titulos = (nombres: string[]) =>
    nombres.map((nombre) => contexto.capas.find((capa) => capa.nombre === nombre)?.titulo ?? nombre).join(", ")
  const partes = [
    accion.mostrar.length > 0 && `${accion.soloEstas ? "Solo se muestran" : "Se muestran"}: ${titulos(accion.mostrar)}`,
    !accion.soloEstas && accion.ocultar.length > 0 && `Se quitaron: ${titulos(accion.ocultar)}`,
  ]
  return partes.filter(Boolean).join(". ")
}
