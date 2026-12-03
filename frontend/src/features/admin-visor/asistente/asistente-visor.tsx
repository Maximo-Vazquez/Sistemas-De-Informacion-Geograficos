import { useEffect, useRef, type ReactNode, type Ref } from "react"
import { Button } from "@/components/ui/button"
import { Kbd } from "@/components/ui/kbd"
import { Spinner } from "@/components/ui/spinner"
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip"
import type { ContextoMapa } from "./acciones"
import { Mascota } from "./mascota"
import { PanelAsistente } from "./panel-asistente"
import type { AsistenteConfig } from "./types"
import { useAsistente } from "./use-asistente"

// Botón flotante en la esquina inferior derecha del mapa: la única entrada al chat.
function Lanzador({ ref, ocupado, onAbrir }: { ref: Ref<HTMLButtonElement>; ocupado: boolean; onAbrir: () => void }) {
  return (
    <Tooltip>
      <TooltipTrigger
        render={
          <Button
            ref={ref}
            variant="outline"
            className="absolute right-3 bottom-3 z-10 size-16 rounded-full bg-background p-0 shadow-lg dark:bg-background"
            aria-label="GeOS"
            aria-keyshortcuts="G"
            aria-expanded={false}
            onClick={onAbrir}
          />
        }
      >
        <Mascota className="size-14" />
        {ocupado && <Spinner className="absolute top-0 right-0 rounded-full bg-background" />}
      </TooltipTrigger>
      <TooltipContent side="left" className="flex items-center gap-2">
        GeOS <Kbd>G</Kbd>
      </TooltipContent>
    </Tooltip>
  )
}

type Props = {
  // El mapa y sus controles.
  children: ReactNode
  abierto: boolean
  onCambiar: (abierto: boolean) => void
  config: AsistenteConfig
  csrf: string
  contexto: ContextoMapa
  hayDibujos: boolean
}

// Reparte el espacio entre el mapa y el chat. La conversación vive acá, así una respuesta en
// curso sigue aunque el panel esté cerrado.
export function MarcoAsistente({ children, abierto, onCambiar, config, csrf, contexto, hayDibujos }: Props) {
  const conversacion = useAsistente(config, csrf, contexto)
  const lanzador = useRef<HTMLButtonElement>(null)
  const devolverFoco = useRef(false)

  // Si la persona cierra el chat, el foco vuelve al botón que lo abre.
  useEffect(() => {
    if (abierto || !devolverFoco.current) return
    devolverFoco.current = false
    lanzador.current?.focus()
  }, [abierto])

  const cerrar = () => {
    devolverFoco.current = true
    onCambiar(false)
  }

  return (
    <div className="flex min-h-0 flex-1 flex-col @2xl:flex-row">
      <div className="relative min-h-0 min-w-0 flex-1 overflow-hidden">
        {children}
        {!abierto && <Lanzador ref={lanzador} ocupado={conversacion.estado !== null} onAbrir={() => onCambiar(true)} />}
      </div>
      {abierto && (
        <PanelAsistente
          {...conversacion}
          disponible={config.disponible}
          // Sin capas cargadas el asistente no tendría catálogo con qué trabajar.
          listo={contexto.capas.length > 0}
          hayDibujos={hayDibujos}
          onQuitarResaltado={contexto.limpiarDibujos}
          onCerrar={cerrar}
        />
      )}
    </div>
  )
}
