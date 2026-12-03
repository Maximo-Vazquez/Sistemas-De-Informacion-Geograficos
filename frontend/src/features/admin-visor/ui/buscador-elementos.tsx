import { useEffect, useId, useMemo, useState } from "react"
import { Search } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { NativeSelect, NativeSelectOption } from "@/components/ui/native-select"
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle, DialogTrigger } from "@/components/ui/dialog"
import { atributosDestacados, nombreElemento } from "../catalogo"
import { buscarElementos, LIMITE_BUSQUEDA } from "../busqueda"
import type { CapaWms } from "../types"
import type { ElementoConCapa } from "./globo-consulta"

type Resultado = Awaited<ReturnType<typeof buscarElementos>>
type Estado = { tipo: "inicial" | "cargando" } | { tipo: "listo"; datos: Resultado } | { tipo: "error" }

export function BuscadorElementos({ capas, activas, url, onElegir }: {
  capas: CapaWms[]
  activas: string[]
  url: string
  onElegir: (elemento: ElementoConCapa) => void
}) {
  const [abierto, setAbierto] = useState(false)
  const id = useId()
  const [texto, setTexto] = useState("")
  const [capa, setCapa] = useState("")
  const [pedido, setPedido] = useState<{ texto: string; capa: string } | null>(null)
  const [estado, setEstado] = useState<Estado>({ tipo: "inicial" })
  const disponibles = useMemo(() => capas.filter((c) => activas.includes(c.nombre)), [capas, activas])

  useEffect(() => {
    if (!abierto || !pedido) { setEstado({ tipo: "inicial" }); return }
    const control = new AbortController()
    setEstado({ tipo: "cargando" })
    const elegidas = disponibles.filter((c) => !pedido.capa || c.nombre === pedido.capa)
    buscarElementos(url, elegidas, pedido.texto, control.signal)
      .then((datos) => !control.signal.aborted && setEstado({ tipo: "listo", datos }))
      .catch(() => !control.signal.aborted && setEstado({ tipo: "error" }))
    return () => control.abort()
  }, [abierto, pedido, disponibles, url])

  const cambiarTexto = (valor: string) => { setTexto(valor); setPedido(null) }
  const capaActual = disponibles.some((c) => c.nombre === capa) ? capa : ""
  const valido = texto.trim().length >= 2 || /^\d$/.test(texto.trim())
  return (
    <Dialog open={abierto} onOpenChange={setAbierto}>
      <DialogTrigger render={<Button variant="outline-primary" size="lg" className="w-full justify-start gap-3 rounded-full bg-background px-4 shadow-lg hover:bg-accent aria-expanded:bg-accent dark:bg-background dark:hover:bg-accent" aria-label="Buscar elementos en capas activas" />}>
        <Search className="shrink-0" />
        <span className="truncate">Buscar elementos</span>
      </DialogTrigger>
      <DialogContent className="flex max-h-[85dvh] flex-col sm:max-w-xl">
        <DialogHeader>
          <DialogTitle>Buscar elementos</DialogTitle>
          <DialogDescription>Buscá por nombre, tipo u otros atributos en las capas activas. Elegí un resultado para ubicarlo y ver sus datos.</DialogDescription>
        </DialogHeader>
        <form className="flex flex-col gap-3" onSubmit={(e) => {
          e.preventDefault()
          if (valido) setPedido({ texto: texto.trim(), capa: capaActual })
        }}>
          <div className="flex flex-col gap-1 text-sm">
            <label htmlFor={id + "-capa"}>Capa</label>
            <NativeSelect id={id + "-capa"} value={capaActual} onChange={(e) => { setCapa(e.target.value); setPedido(null) }}>
              <NativeSelectOption value="">Todas las capas activas ({disponibles.length})</NativeSelectOption>
              {disponibles.map((c) => <NativeSelectOption key={c.nombre} value={c.nombre}>{c.titulo}</NativeSelectOption>)}
            </NativeSelect>
          </div>
          <label className="flex flex-col gap-1 text-sm">
            Texto o número
            <Input autoFocus value={texto} maxLength={120} onChange={(e) => cambiarTexto(e.target.value)}
              placeholder="Por ejemplo, Resistencia o Camino pavimentado" />
          </label>
          <Button type="submit" disabled={!valido || !disponibles.length || estado.tipo === "cargando"}>
            <Search data-icon="inline-start" /> {estado.tipo === "cargando" ? "Buscando…" : "Buscar"}
          </Button>
        </form>
        <div className="min-h-0 overflow-y-auto" aria-live="polite" aria-busy={estado.tipo === "cargando"}>
          {!disponibles.length && <p className="text-sm text-muted-foreground">Agregá una capa al mapa para buscar sus elementos.</p>}
          {estado.tipo === "inicial" && disponibles.length > 0 && <p className="text-sm text-muted-foreground">Ingresá al menos dos letras o un número. Se busca en toda la capa.</p>}
          {estado.tipo === "cargando" && <p role="status" className="text-sm text-muted-foreground">Consultando las capas activas…</p>}
          {estado.tipo === "error" && <p role="alert" className="text-sm text-destructive">No se pudo completar la búsqueda. Volvé a pulsar Buscar.</p>}
          {estado.tipo === "listo" && <>
            {estado.datos.fallos.length > 0 && <p role="alert" className="mb-3 text-sm text-destructive">
              No se pudieron consultar {estado.datos.fallos.join(", ")}. Podés reintentar con Buscar.
            </p>}
            {!estado.datos.grupos.length && !estado.datos.fallos.length && <p className="text-sm text-muted-foreground">No hay coincidencias. Probá con otra palabra o capa.</p>}
            {estado.datos.grupos.map((grupo) => (
              <section key={grupo.capa.nombre} aria-label={grupo.capa.titulo} className="mb-3">
                <h3 className="mb-1 text-sm font-medium">{grupo.capa.titulo}</h3>
                {grupo.total > LIMITE_BUSQUEDA && <p className="mb-1 text-xs text-muted-foreground">Primeros {LIMITE_BUSQUEDA} resultados. Afiná la búsqueda para ver otros elementos.</p>}
                <ul className="divide-y rounded-lg border">
                  {grupo.elementos.map((elemento) => <li key={elemento.id}>
                    <Button variant="ghost" className="h-auto w-full justify-start px-3 py-2 text-left whitespace-normal"
                      onClick={() => { setAbierto(false); onElegir({ ...elemento, capaWms: grupo.capa }) }}>
                      <span className="min-w-0">
                        <span className="block">{nombreElemento(elemento.feature.getProperties(), elemento.id)}</span>
                        <span className="block text-xs font-normal text-muted-foreground">
                          {atributosDestacados(grupo.capa.nombre, elemento.feature.getProperties()).slice(0, 2).map((a) => a.valor).join(" · ") || elemento.id}
                        </span>
                      </span>
                    </Button>
                  </li>)}
                </ul>
              </section>
            ))}
          </>}
        </div>
      </DialogContent>
    </Dialog>
  )
}
