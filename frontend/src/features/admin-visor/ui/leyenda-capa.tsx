import { useEffect, useRef, useState } from "react"
import { Button } from "@/components/ui/button"
import { urlLeyenda } from "../ogc"
import type { CapaWms } from "../types"
import { MuestraSimbolo, type Simbolizador } from "./muestra-simbolo"

type Regla = { name?: string; title?: string; symbolizers?: Simbolizador[] }
type Leyenda = { Legend?: { rules?: Regla[] }[] }
// Una leyenda por URL durante la visita. Ocultar una capa o cambiar el tema reutiliza sus reglas.
const cache = new Map<string, Regla[]>()

export function LeyendaCapa({ wmsUrl, capa }: { wmsUrl: string; capa: CapaWms }) {
  const url = urlLeyenda(wmsUrl, capa.nombre)
  const [intento, reintentar] = useState(0)
  const [fallo, setFallo] = useState(false)
  const [reglas, setReglas] = useState(() => cache.get(url))
  const espera = useRef<HTMLParagraphElement>(null)

  useEffect(() => {
    const guardada = cache.get(url)
    setReglas(guardada)
    setFallo(false)
    if (guardada || !espera.current) return
    const control = new AbortController()
    async function leer() {
      const respuesta = await fetch(url, { signal: control.signal })
      if (!respuesta.ok) throw new Error()
      const datos: Leyenda = await respuesta.json()
      const lista = datos.Legend?.flatMap((leyenda) => leyenda.rules ?? [])
      if (!lista) throw new Error()
      if (!control.signal.aborted) {
        cache.set(url, lista)
        setReglas(lista)
      }
    }
    // Al agregar todo el catálogo, pedimos solo las filas que se acercan al área visible.
    const observador = new IntersectionObserver((entradas) => {
      if (!entradas.some((entrada) => entrada.isIntersecting)) return
      observador.disconnect()
      leer().catch(() => { if (!control.signal.aborted) setFallo(true) })
    }, { rootMargin: "160px" })
    observador.observe(espera.current)
    return () => {
      observador.disconnect()
      control.abort()
    }
  }, [url, intento])

  if (fallo) return (
    <div className="flex flex-wrap items-center gap-1 text-xs text-muted-foreground" role="status">
      No se pudo leer la leyenda.
      <Button size="xs" variant="ghost" onClick={() => { setFallo(false); reintentar(intento + 1) }}>Reintentar</Button>
    </div>
  )
  if (!reglas?.length) return <p ref={espera} className="text-xs text-muted-foreground" role="status">
    {reglas ? "El estilo no tiene clases." : "Cargando leyenda…"}
  </p>
  return (
    <ul aria-label={`Simbología de ${capa.titulo}`} className="grid gap-1 border-l border-border pl-2">
      {reglas.map((regla, i) => {
        const titulo = regla.title || regla.name || (reglas.length === 1 ? capa.titulo : `Clase ${i + 1}`)
        const escala = titulo.match(/ \(desde (1:[\d.]+)\)$/)
        return <li key={i} className="flex items-center gap-2 text-xs leading-snug">
          <MuestraSimbolo simbolos={regla.symbolizers ?? []} />
          <span>{escala ? titulo.slice(0, escala.index) : titulo}
            {escala && <small className="block text-muted-foreground">Desde {escala[1]}</small>}
          </span>
        </li>
      })}
    </ul>
  )
}
