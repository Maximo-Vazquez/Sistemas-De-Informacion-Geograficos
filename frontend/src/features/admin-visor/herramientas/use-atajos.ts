import { useEffect } from "react"
import type { Herramienta } from "../types"
import { TECLAS } from "../ui/barra-herramientas"

const esCampoDeTexto = (destino: EventTarget | null) =>
  destino instanceof HTMLElement && (destino.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(destino.tagName))

type Acciones = {
  herramienta: (herramienta: Herramienta) => void
  catalogo: () => void
  asistente: () => void
  ayuda: () => void
  capas: () => void
}

// Atajos de teclado del visor. No actúan mientras se escribe en un campo ni con Ctrl, Alt o Cmd.
export function useAtajos({ herramienta, catalogo, asistente, ayuda, capas }: Acciones) {
  useEffect(() => {
    const alTeclear = (evento: KeyboardEvent) => {
      if (evento.ctrlKey || evento.metaKey || evento.altKey || esCampoDeTexto(evento.target)) return
      const tecla = evento.key.toLowerCase()
      const especiales: Record<string, () => void> = {
        escape: () => herramienta("navegar"),
        c: catalogo,
        g: asistente,
        l: capas,
        "?": ayuda,
      }
      const accion = especiales[tecla] ?? (TECLAS[tecla] ? () => herramienta(TECLAS[tecla]) : undefined)
      if (!accion) return
      if (tecla !== "escape") evento.preventDefault()
      accion()
    }
    window.addEventListener("keydown", alTeclear)
    return () => window.removeEventListener("keydown", alTeclear)
  }, [herramienta, catalogo, asistente, ayuda, capas])
}
