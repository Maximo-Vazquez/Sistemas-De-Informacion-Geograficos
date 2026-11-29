import { MapPin } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Bubble, BubbleContent } from "@/components/ui/bubble"
import { Message, MessageContent } from "@/components/ui/message"
import {
  MessageScroller,
  MessageScrollerButton,
  MessageScrollerContent,
  MessageScrollerItem,
  MessageScrollerProvider,
  MessageScrollerViewport,
} from "@/components/ui/message-scroller"
import { Spinner } from "@/components/ui/spinner"
import type { MensajeChat } from "./types"

const SUGERENCIAS = [
  "¿Qué escuelas hay a menos de 5 km de la RN 16?",
  "¿Qué cursos de agua cruzan la RN 11?",
  "Llevame a Resistencia",
]

function Burbuja({ mensaje }: { mensaje: MensajeChat }) {
  const propio = mensaje.autor === "usuario"
  return (
    <Message align={propio ? "end" : "start"}>
      <MessageContent>
        {mensaje.acciones.map((accion, indice) => (
          <p key={indice} className="flex items-start gap-1.5 text-xs text-muted-foreground">
            <MapPin aria-hidden className="mt-0.5 size-3 shrink-0" />
            {accion}
          </p>
        ))}
        {mensaje.texto && (
          <Bubble variant={propio ? "default" : "muted"} align={propio ? "end" : "start"}>
            <BubbleContent className="whitespace-pre-wrap">{mensaje.texto}</BubbleContent>
          </Bubble>
        )}
        {mensaje.error && (
          <Bubble variant="destructive">
            <BubbleContent role="alert">{mensaje.error}</BubbleContent>
          </Bubble>
        )}
      </MessageContent>
    </Message>
  )
}

// Lista de mensajes que sigue la respuesta mientras llega; vacía, ofrece preguntas de ejemplo.
export function Conversacion({
  mensajes,
  estado,
  onSugerencia,
}: {
  mensajes: MensajeChat[]
  estado: string | null
  onSugerencia: (texto: string) => void
}) {
  if (mensajes.length === 0) {
    return (
      <div className="flex h-full flex-col justify-end gap-2 p-3">
        {SUGERENCIAS.map((sugerencia) => (
          <Button
            key={sugerencia}
            variant="outline"
            size="sm"
            className="h-auto justify-start py-2 text-left whitespace-normal"
            onClick={() => onSugerencia(sugerencia)}
          >
            {sugerencia}
          </Button>
        ))}
      </div>
    )
  }
  return (
    <MessageScrollerProvider autoScroll defaultScrollPosition="end">
      <MessageScroller>
        <MessageScrollerViewport>
          <MessageScrollerContent aria-live="polite" className="gap-3 p-3">
            {mensajes.map((mensaje) => (
              <MessageScrollerItem key={mensaje.id}>
                <Burbuja mensaje={mensaje} />
              </MessageScrollerItem>
            ))}
            {estado && (
              <MessageScrollerItem>
                <p className="flex items-center gap-2 text-xs text-muted-foreground">
                  <Spinner />
                  {estado}
                </p>
              </MessageScrollerItem>
            )}
          </MessageScrollerContent>
        </MessageScrollerViewport>
        <MessageScrollerButton />
      </MessageScroller>
    </MessageScrollerProvider>
  )
}
