import { ListMinus, ListPlus } from "lucide-react"
import {
  Command,
  CommandDialog,
  CommandEmpty,
  CommandGroup,
  CommandInput,
  CommandItem,
  CommandList,
  CommandSeparator,
} from "@/components/ui/command"
import { ORDEN_GRUPOS } from "../catalogo"
import type { CapaWms } from "../types"

// Suma o quita varias capas de una vez: si ya están todas en el mapa, la acción las quita.
function AccionVarias({ capas, activas, valor, todas, onAgregar, onQuitar }: {
  capas: CapaWms[]
  activas: string[]
  valor: string
  todas: string
  onAgregar: (nombres: string[]) => void
  onQuitar: (nombres: string[]) => void
}) {
  const nombres = capas.map((capa) => capa.nombre)
  const completas = nombres.every((nombre) => activas.includes(nombre))
  const Icono = completas ? ListMinus : ListPlus
  return (
    <CommandItem value={valor} onSelect={() => (completas ? onQuitar(nombres) : onAgregar(nombres))}>
      <Icono aria-hidden />
      <span className="flex-1">{completas ? `Quitar ${todas} del mapa` : `Agregar ${todas}`}</span>
      <span className="text-xs text-muted-foreground tabular-nums">{nombres.length}</span>
    </CommandItem>
  )
}

// Catálogo de las capas publicadas: buscar y sumar o quitar del mapa sin cerrar el diálogo.
export function CatalogoCapas({ abierto, onAbierto, capas, activas, onAlternar, onAgregar, onQuitar }: {
  abierto: boolean
  onAbierto: (abierto: boolean) => void
  capas: CapaWms[]
  activas: string[]
  onAlternar: (nombre: string) => void
  onAgregar: (nombres: string[]) => void
  onQuitar: (nombres: string[]) => void
}) {
  const grupos = [...ORDEN_GRUPOS]
    .reverse()
    .map((titulo) => ({ titulo, capas: capas.filter((capa) => capa.grupo === titulo) }))
    .filter((grupo) => grupo.capas.length > 0)
  const acciones = { activas, onAgregar, onQuitar }
  return (
    <CommandDialog
      open={abierto}
      onOpenChange={onAbierto}
      title="Agregar capas"
      description="Buscá una capa y elegila para sumarla o quitarla del mapa."
      showCloseButton
    >
      <Command>
        <CommandInput placeholder="Buscar capa… (por ejemplo: puentes, ríos, rutas)" />
        <CommandList className="max-h-[60dvh]">
          <CommandEmpty>Ninguna capa coincide.</CommandEmpty>
          <CommandGroup>
            <AccionVarias capas={capas} valor="agregar quitar todas las capas" todas="todas las capas" {...acciones} />
          </CommandGroup>
          <CommandSeparator />
          {grupos.map((grupo) => (
            <CommandGroup key={grupo.titulo} heading={grupo.titulo}>
              {grupo.capas.length > 1 && (
                <AccionVarias
                  capas={grupo.capas}
                  valor={`todas las capas del grupo ${grupo.titulo}`}
                  todas={`las ${grupo.capas.length} capas del grupo`}
                  {...acciones}
                />
              )}
              {grupo.capas.map((capa) => {
                const enMapa = activas.includes(capa.nombre)
                return (
                  <CommandItem
                    key={capa.nombre}
                    value={`${capa.titulo} ${grupo.titulo}`}
                    onSelect={() => onAlternar(capa.nombre)}
                    data-checked={enMapa}
                  >
                    <span className="flex-1">{capa.titulo}</span>
                    {enMapa && <span className="text-xs text-muted-foreground">En el mapa</span>}
                  </CommandItem>
                )
              })}
            </CommandGroup>
          ))}
        </CommandList>
      </Command>
    </CommandDialog>
  )
}
