import { useState, type FormEvent, type KeyboardEvent } from "react"
import { Bot, Eraser, RotateCcw, SendHorizontal, Square } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Textarea } from "@/components/ui/textarea"
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip"
import { PanelFlotante } from "../ui/panel-flotante"
import type { ContextoMapa } from "./acciones"
import { Conversacion } from "./conversacion"
import type { AsistenteConfig } from "./types"
import { useAsistente } from "./use-asistente"

function Entrada({ ocupado, onEnviar, onDetener }: { ocupado: boolean; onEnviar: (texto: string) => void; onDetener: () => void }) {
  const [texto, setTexto] = useState("")
  const enviar = (evento?: FormEvent) => {
    evento?.preventDefault()
    if (ocupado || !texto.trim()) return
    onEnviar(texto.trim())
    setTexto("")
  }
  // Enter envía y Mayús + Enter agrega un renglón.
  const alTeclear = (evento: KeyboardEvent) => {
    if (evento.key !== "Enter" || evento.shiftKey || evento.nativeEvent.isComposing) return
    evento.preventDefault()
    enviar()
  }
  return (
    <form onSubmit={enviar} className="flex w-full items-end gap-2">
      <Textarea
        aria-label="Mensaje para el asistente"
        placeholder="Preguntá sobre el mapa…"
        maxLength={1000}
        rows={1}
        className="max-h-24 min-h-9 resize-none"
        value={texto}
        onChange={(evento) => setTexto(evento.target.value)}
        onKeyDown={alTeclear}
      />
      {ocupado ? (
        <Button type="button" variant="outline" size="icon" aria-label="Detener" onClick={onDetener}>
          <Square />
        </Button>
      ) : (
        <Button type="submit" size="icon" aria-label="Enviar" disabled={!texto.trim()}>
          <SendHorizontal />
        </Button>
      )}
    </form>
  )
}

// Botón de la columna de herramientas que abre y cierra el chat.
export function BotonAsistente({ abierto, onAlternar }: { abierto: boolean; onAlternar: () => void }) {
  return (
    <div className="rounded-xl border bg-background/95 p-1 shadow-lg backdrop-blur-md">
      <Tooltip>
        <TooltipTrigger
          render={
            <Button
              variant={abierto ? "default" : "ghost"}
              size="icon"
              className="size-10"
              aria-label="Asistente"
              aria-expanded={abierto}
              onClick={onAlternar}
            />
          }
        >
          <Bot className="size-5" />
        </TooltipTrigger>
        <TooltipContent side="right">Asistente</TooltipContent>
      </Tooltip>
    </div>
  )
}

type Props = {
  abierto: boolean
  onCerrar: () => void
  config: AsistenteConfig
  csrf: string
  contexto: ContextoMapa
  hayDibujos: boolean
}

// Panel de chat: el asistente consulta los datos y maneja las capas y la vista. Queda montado
// aunque esté cerrado, así una respuesta en curso no se pierde.
export function AsistenteVisor({ abierto, onCerrar, config, csrf, contexto, hayDibujos }: Props) {
  const { mensajes, estado, enviar, detener, reiniciar } = useAsistente(config, csrf, contexto)
  // Sin capas cargadas el asistente no tendría catálogo con qué trabajar.
  const listo = contexto.capas.length > 0
  if (!abierto) return null

  return (
    // Queda por encima de la barra de estado, que en pantallas angostas ocupa dos renglones.
    <div className="pointer-events-none absolute inset-x-3 top-3 bottom-20 z-10 flex flex-col items-end justify-end">
      <PanelFlotante
        icono={<Bot />}
        titulo="Asistente"
        descripcion="Analiza y muestra datos en el mapa y prepara elementos nuevos. Puede equivocarse: verificalos."
        onCerrar={onCerrar}
        acciones={config.disponible && listo && <Entrada ocupado={estado !== null} onEnviar={enviar} onDetener={detener} />}
      >
        {config.disponible ? (
          <>
            <div className="h-[min(22rem,40dvh)]">
              <Conversacion mensajes={mensajes} estado={estado} onSugerencia={enviar} />
            </div>
            {(mensajes.length > 0 || hayDibujos) && (
              <div className="flex justify-end gap-1 border-t px-3 py-1.5">
                {hayDibujos && (
                  <Button variant="ghost" size="xs" onClick={contexto.limpiarDibujos}>
                    <Eraser /> Quitar resaltado
                  </Button>
                )}
                <Button variant="ghost" size="xs" onClick={reiniciar}>
                  <RotateCcw /> Nueva conversación
                </Button>
              </div>
            )}
          </>
        ) : (
          <p className="p-3 text-sm text-muted-foreground">
            Para usarlo, cargá <code>DEEPSEEK_API_KEY</code> en el archivo <code>.env</code> y reiniciá la aplicación.
          </p>
        )}
      </PanelFlotante>
    </div>
  )
}
