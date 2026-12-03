import { useCallback, useEffect, useRef, useState } from "react"
import { aplicarAccion, type ContextoMapa } from "./acciones"
import { pedirRespuesta } from "./api"
import type { AsistenteConfig, EventoAsistente, MensajeChat } from "./types"

function mensajeNuevo(autor: MensajeChat["autor"], texto: string): MensajeChat {
  return { id: crypto.randomUUID(), autor, texto, acciones: [] }
}

// Conversación con el asistente: envía el mensaje con el estado del mapa, va mostrando la
// respuesta a medida que llega y aplica las acciones sobre el mapa.
export function useAsistente(config: AsistenteConfig, csrf: string, contexto: ContextoMapa) {
  const [mensajes, setMensajes] = useState<MensajeChat[]>(() =>
    config.historial.flatMap(({ usuario, asistente }) => [mensajeNuevo("usuario", usuario), mensajeNuevo("asistente", asistente)]),
  )
  // Texto de lo que está haciendo; null cuando está libre.
  const [estado, setEstado] = useState<string | null>(null)
  const control = useRef<AbortController | null>(null)
  const ultimaPregunta = useRef("")
  // Las acciones llegan durante el streaming: se aplican con el estado del mapa más reciente.
  const mapaActual = useRef(contexto)
  useEffect(() => {
    mapaActual.current = contexto
  })
  useEffect(() => () => control.current?.abort(), [])

  const enviar = useCallback(
    async (texto: string) => {
      const respuesta = mensajeNuevo("asistente", "")
      const cambiar = (cambio: (mensaje: MensajeChat) => Partial<MensajeChat>) =>
        setMensajes((actuales) =>
          actuales.map((mensaje) => (mensaje.id === respuesta.id ? { ...mensaje, ...cambio(mensaje) } : mensaje)),
        )
      const recibir = ({ evento, datos }: EventoAsistente) => {
        if (evento === "estado") setEstado(datos.mensaje)
        else if (evento === "texto") cambiar((mensaje) => ({ texto: mensaje.texto + datos.delta }))
        else if (evento === "accion") {
          const hecho = aplicarAccion(datos, mapaActual.current)
          cambiar((mensaje) => ({ acciones: [...mensaje.acciones, hecho] }))
        } else if (evento === "fin") cambiar(() => ({ texto: datos.respuesta }))
        else cambiar(() => ({ error: datos.mensaje }))
      }

      control.current?.abort()
      const actual = new AbortController()
      control.current = actual
      ultimaPregunta.current = texto
      setMensajes((actuales) => [...actuales, mensajeNuevo("usuario", texto), respuesta])
      setEstado("Pensando…")
      const { capas, activas, limpiarDibujos } = mapaActual.current
      // Cada pregunta empieza con el mapa sin resaltados anteriores.
      limpiarDibujos()
      const cuerpo = {
        mensaje: texto,
        capas: capas.map(({ nombre, titulo }) => ({ nombre, titulo })),
        activas: activas.visibles.map((capa) => capa.nombre),
      }
      try {
        let terminado = false
        for await (const evento of pedirRespuesta(config.url, csrf, cuerpo, actual.signal)) {
          terminado ||= evento.evento === "fin" || evento.evento === "error"
          recibir(evento)
        }
        if (!terminado) cambiar(() => ({ error: "La respuesta se cortó. Intentá de nuevo." }))
      } catch (error) {
        const detenido = actual.signal.aborted
        cambiar(() => ({ error: detenido ? "Respuesta detenida." : error instanceof Error ? error.message : "No se pudo consultar." }))
      } finally {
        if (control.current === actual) setEstado(null)
      }
    },
    [config.url, csrf],
  )

  const detener = useCallback(() => control.current?.abort(), [])

  // Vuelve a mandar la última pregunta: se quita el intento fallido para no duplicarla.
  const reintentar = useCallback(() => {
    if (!ultimaPregunta.current) return
    setMensajes((actuales) => actuales.slice(0, -2))
    void enviar(ultimaPregunta.current)
  }, [enviar])

  const reiniciar = useCallback(async () => {
    control.current?.abort()
    const respuesta = await fetch(config.reiniciarUrl, { method: "POST", headers: { "X-CSRFToken": csrf } })
    if (!respuesta.ok) return
    mapaActual.current.limpiarDibujos()
    setMensajes([])
  }, [config.reiniciarUrl, csrf])

  return { mensajes, estado, enviar, detener, reintentar, reiniciar }
}
