import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from "@/components/ui/dialog"
import { Kbd } from "@/components/ui/kbd"
import { HERRAMIENTAS } from "./barra-herramientas"

const GENERALES: { teclas: string[]; accion: string }[] = [
  { teclas: ["C"], accion: "Abrir el catálogo de capas" },
  { teclas: ["L"], accion: "Mostrar u ocultar el panel de capas" },
  { teclas: ["G"], accion: "Abrir GeOS" },
  { teclas: ["Esc"], accion: "Volver a Navegar o cerrar el panel abierto" },
  { teclas: ["?"], accion: "Mostrar esta lista" },
]

const AL_DIBUJAR: { teclas: string[]; accion: string }[] = [
  { teclas: ["Enter"], accion: "Terminar la línea o el polígono" },
  { teclas: ["Retroceso"], accion: "Quitar el último punto (dibujo y medición)" },
  { teclas: ["Doble clic"], accion: "Terminar el trazo o la medición" },
]

function Lista({ titulo, filas }: { titulo: string; filas: { teclas: string[]; accion: string }[] }) {
  return (
    <section className="flex flex-col gap-1.5">
      <h3 className="text-xs font-medium text-muted-foreground">{titulo}</h3>
      <dl className="flex flex-col divide-y rounded-lg border">
        {filas.map(({ teclas, accion }) => (
          <div key={accion} className="flex items-center justify-between gap-3 px-3 py-1.5 text-sm">
            <dt>{accion}</dt>
            <dd className="flex shrink-0 gap-1">
              {teclas.map((tecla) => (
                <Kbd key={tecla}>{tecla}</Kbd>
              ))}
            </dd>
          </div>
        ))}
      </dl>
    </section>
  )
}

// Lista de atajos del visor (tecla ?). Las herramientas salen de la misma tabla que la barra.
export function Atajos({ abierto, onAbierto }: { abierto: boolean; onAbierto: (abierto: boolean) => void }) {
  const herramientas = HERRAMIENTAS.map(({ etiqueta, tecla }) => ({ teclas: [tecla], accion: etiqueta }))
  return (
    <Dialog open={abierto} onOpenChange={onAbierto}>
      <DialogContent className="max-h-[85dvh] overflow-y-auto sm:max-w-md">
        <DialogHeader>
          <DialogTitle>Atajos de teclado</DialogTitle>
          <DialogDescription>Funcionan con el foco en el mapa o en los paneles, no mientras escribís.</DialogDescription>
        </DialogHeader>
        <div className="flex flex-col gap-4">
          <Lista titulo="Herramientas" filas={herramientas} />
          <Lista titulo="Generales" filas={GENERALES} />
          <Lista titulo="Al dibujar o medir" filas={AL_DIBUJAR} />
        </div>
      </DialogContent>
    </Dialog>
  )
}
