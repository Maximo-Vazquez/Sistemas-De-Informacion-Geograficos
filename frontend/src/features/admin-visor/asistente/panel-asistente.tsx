import { useState, type KeyboardEvent } from "react"
import { Eraser, Maximize2, Minimize2, RotateCcw, X } from "lucide-react"
import { Button } from "@/components/ui/button"
import { cn } from "@/lib/utils"
import { Conversacion } from "./conversacion"
import { Entrada } from "./entrada"
import { Mascota } from "./mascota"
import type { useAsistente } from "./use-asistente"

type Props = ReturnType<typeof useAsistente> & {
  // Hay clave configurada y el catálogo de capas ya cargó.
  disponible: boolean
  listo: boolean
  hayDibujos: boolean
  onQuitarResaltado: () => void
  onCerrar: () => void
}

function Encabezado({ ampliado, onAmpliar, onCerrar }: { ampliado: boolean; onAmpliar: () => void; onCerrar: () => void }) {
  return (
    <header className="flex items-center gap-2.5 border-b px-3 py-2">
      <Mascota className="size-10" />
      <div className="min-w-0 flex-1">
        <h2 className="text-sm font-medium">GeOS</h2>
        <p className="text-xs text-muted-foreground">Puede equivocarse: verificá los datos.</p>
      </div>
      <Button variant="ghost" size="icon-sm" aria-label={ampliado ? "Reducir chat" : "Ampliar chat"} onClick={onAmpliar}>
        {ampliado ? <Minimize2 /> : <Maximize2 />}
      </Button>
      <Button variant="ghost" size="icon-sm" aria-label="Cerrar" onClick={onCerrar}>
        <X />
      </Button>
    </header>
  )
}

// Panel acoplado al mapa: a la derecha si hay ancho y abajo si no. El mapa se achica en lugar de
// quedar tapado, así se ve lo que el asistente dibuja. No es modal y Esc lo cierra.
export function PanelAsistente(props: Props) {
  const { mensajes, estado, enviar, detener, reintentar, reiniciar, disponible, listo, hayDibujos, onQuitarResaltado, onCerrar } =
    props
  const [ampliado, setAmpliado] = useState(false)
  const alTeclear = (evento: KeyboardEvent) => {
    if (evento.key !== "Escape") return
    evento.stopPropagation()
    onCerrar()
  }
  return (
    <section
      aria-label="GeOS"
      onKeyDown={alTeclear}
      className={cn(
        "flex min-h-0 shrink-0 flex-col border-t bg-background @2xl:h-auto @2xl:border-t-0 @2xl:border-l",
        ampliado ? "h-[80%] @2xl:w-[min(30rem,60%)]" : "h-1/2 @2xl:w-80 @5xl:w-96",
      )}
    >
      <Encabezado ampliado={ampliado} onAmpliar={() => setAmpliado(!ampliado)} onCerrar={onCerrar} />
      {disponible ? (
        <>
          <div className="min-h-0 flex-1">
            <Conversacion mensajes={mensajes} estado={estado} onSugerencia={enviar} onReintentar={reintentar} />
          </div>
          <footer className="flex flex-col gap-1.5 border-t p-3">
            {(mensajes.length > 0 || hayDibujos) && (
              <div className="flex flex-wrap justify-end gap-1">
                {hayDibujos && (
                  <Button variant="ghost" size="xs" onClick={onQuitarResaltado}>
                    <Eraser /> Quitar resaltado
                  </Button>
                )}
                <Button variant="ghost" size="xs" onClick={reiniciar}>
                  <RotateCcw /> Nueva conversación
                </Button>
              </div>
            )}
            {listo && <Entrada ocupado={estado !== null} onEnviar={enviar} onDetener={detener} />}
          </footer>
        </>
      ) : (
        <p className="p-3 text-sm text-muted-foreground">
          Para usarlo, cargá <code>DEEPSEEK_API_KEY</code> en el archivo <code>.env</code> y reiniciá la aplicación.
        </p>
      )}
    </section>
  )
}
