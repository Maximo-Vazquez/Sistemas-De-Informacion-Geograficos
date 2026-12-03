import { useCallback, useEffect, useRef, useState } from "react"
import Feature from "ol/Feature"
import type OlMap from "ol/Map"
import type { Geometry, LineString, Polygon } from "ol/geom"
import { Draw, Modify, Snap } from "ol/interaction"
import type VectorSource from "ol/source/Vector"
import { estiloPuntero } from "../mapa/estilos"
import type { TipoGeometria } from "../types"

// Trazo de una línea o un polígono que se está marcando: permite terminarlo o deshacer el último punto.
export type TrazoEnCurso = { vertices: number; minimo: number; terminar: () => void; quitarUltimo: () => void }

const MINIMO: Partial<Record<TipoGeometria, number>> = { LineString: 2, Polygon: 3 }

// Puntos ya marcados: el boceto suma el que sigue al puntero (y, en el polígono, el cierre). Al
// empezar, antes de mover el puntero, el boceto trae solo el primer punto repetido: cuenta como uno.
function marcados(geometria: Geometry | undefined) {
  if (!geometria) return 0
  const tipo = geometria.getType()
  if (tipo === "LineString") return Math.max(1, (geometria as LineString).getCoordinates().length - 1)
  return tipo === "Polygon" ? Math.max(1, (geometria as Polygon).getCoordinates()[0].length - 2) : 0
}

const esCampoDeTexto = (destino: EventTarget | null) =>
  destino instanceof HTMLElement && (destino.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(destino.tagName))

// Dibujo del elemento nuevo: primero se traza (Draw) y después se pueden mover sus vértices
// (Modify) hasta guardarlo o descartarlo. Hay un solo elemento en curso por vez.
export function useDibujo(mapa: OlMap | null, activo: boolean, tipo: TipoGeometria, fuente: VectorSource) {
  const [geometria, setGeometria] = useState<Geometry | null>(null)
  const [vertices, setVertices] = useState(0)
  const interaccion = useRef<Draw | null>(null)

  const descartar = useCallback(() => {
    fuente.clear()
    setGeometria(null)
  }, [fuente])

  // Carga una geometría ya armada (la propone el asistente) para revisarla antes de guardar.
  const precargar = useCallback(
    (propuesta: Geometry) => {
      fuente.clear()
      fuente.addFeature(new Feature(propuesta))
      setGeometria(propuesta)
    },
    [fuente],
  )

  useEffect(() => {
    if (!mapa || !activo || geometria) return
    const dibujo = new Draw({ source: fuente, type: tipo, style: estiloPuntero("success") })
    interaccion.current = dibujo
    dibujo.on("drawstart", (evento) => {
      const boceto = evento.feature.getGeometry()
      setVertices(marcados(boceto))
      boceto?.on("change", () => setVertices(marcados(boceto)))
    })
    dibujo.on("drawabort", () => setVertices(0))
    dibujo.on("drawend", (evento) => {
      setVertices(0)
      setGeometria(evento.feature.getGeometry() ?? null)
    })
    // Enter termina el trazo y Retroceso borra el último punto, como los botones del panel.
    const alTeclear = (evento: KeyboardEvent) => {
      if (esCampoDeTexto(evento.target)) return
      if (evento.key === "Enter") dibujo.finishDrawing()
      if (evento.key === "Backspace") dibujo.removeLastPoint()
    }
    window.addEventListener("keydown", alTeclear)
    mapa.addInteraction(dibujo)
    return () => {
      window.removeEventListener("keydown", alTeclear)
      mapa.removeInteraction(dibujo)
      interaccion.current = null
      setVertices(0)
    }
  }, [mapa, activo, tipo, fuente, geometria])

  useEffect(() => {
    if (!mapa || !activo || !geometria) return
    const edicion = new Modify({ source: fuente, style: estiloPuntero("success") })
    const iman = new Snap({ source: fuente })
    mapa.addInteraction(edicion)
    mapa.addInteraction(iman)
    return () => {
      mapa.removeInteraction(edicion)
      mapa.removeInteraction(iman)
    }
  }, [mapa, activo, fuente, geometria])

  // Al salir de la herramienta o cambiar el tipo de geometría se descarta lo dibujado.
  useEffect(() => {
    if (!activo) descartar()
  }, [activo, descartar])
  useEffect(() => {
    setGeometria((actual) => {
      if (!actual || actual.getType() === tipo) return actual
      fuente.clear()
      return null
    })
  }, [tipo, fuente])

  const minimo = MINIMO[tipo]
  const trazo: TrazoEnCurso | null =
    minimo && vertices > 0
      ? {
          vertices,
          minimo,
          terminar: () => interaccion.current?.finishDrawing(),
          quitarUltimo: () => interaccion.current?.removeLastPoint(),
        }
      : null

  return { geometria, descartar, precargar, trazo }
}
