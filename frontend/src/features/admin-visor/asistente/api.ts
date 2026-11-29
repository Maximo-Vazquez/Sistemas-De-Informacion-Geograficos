import type { EventoAsistente } from "./types"

// Pedido al asistente: POST con CSRF y respuesta como eventos SSE leídos del cuerpo
// (EventSource no permite POST).

function leerEvento(bloque: string): EventoAsistente | null {
  const evento = bloque.match(/^event: (.+)$/m)?.[1]
  const datos = bloque.match(/^data: (.+)$/m)?.[1]
  return evento && datos ? ({ evento, datos: JSON.parse(datos) } as EventoAsistente) : null
}

async function mensajeDeError(respuesta: Response) {
  if (respuesta.redirected) return "La sesión venció. Recargá la página."
  const cuerpo = await respuesta.json().catch(() => null)
  return typeof cuerpo?.error === "string" ? cuerpo.error : `El asistente no respondió (${respuesta.status}).`
}

export async function* pedirRespuesta(
  url: string,
  csrf: string,
  cuerpo: object,
  signal: AbortSignal,
): AsyncGenerator<EventoAsistente> {
  const respuesta = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-CSRFToken": csrf },
    body: JSON.stringify(cuerpo),
    signal,
  })
  const esStream = respuesta.headers.get("content-type")?.startsWith("text/event-stream")
  if (!respuesta.ok || !esStream || !respuesta.body) throw new Error(await mensajeDeError(respuesta))
  const lector = respuesta.body.pipeThrough(new TextDecoderStream()).getReader()
  let pendiente = ""
  for (;;) {
    const { value, done } = await lector.read()
    if (done) return
    const bloques = (pendiente + value).split("\n\n")
    pendiente = bloques.pop() ?? ""
    for (const bloque of bloques) {
      const evento = leerEvento(bloque)
      if (evento) yield evento
    }
  }
}
