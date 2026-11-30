import { useEffect, useRef, useState, type FormEvent, type KeyboardEvent } from "react"
import { SendHorizontal, Square } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Textarea } from "@/components/ui/textarea"

export function Entrada({ ocupado, onEnviar, onDetener }: { ocupado: boolean; onEnviar: (texto: string) => void; onDetener: () => void }) {
  const [texto, setTexto] = useState("")
  const campo = useRef<HTMLTextAreaElement>(null)
  // Al abrir el chat se puede escribir enseguida; en táctil no, para no desplegar el teclado solo.
  useEffect(() => {
    if (window.matchMedia("(pointer: fine)").matches) campo.current?.focus()
  }, [])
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
        ref={campo}
        aria-label="Mensaje para GeOS"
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
