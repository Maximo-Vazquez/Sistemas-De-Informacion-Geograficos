// Contrato con apps/asistente (Django): datos de la página y eventos del streaming.

export type AsistenteConfig = {
  url: string
  reiniciarUrl: string
  // Hay DEEPSEEK_API_KEY configurada (la clave nunca llega al navegador).
  disponible: boolean
  historial: { usuario: string; asistente: string }[]
}

import type { TipoGeometria } from "../types"

export type Punto = [number, number]

// Geometría GeoJSON en lon/lat que el mapa resalta según su papel en el análisis.
export type Trazo = { rol: "area" | "origen" | "resultado" | "conexion"; geometria: object; etiqueta: string }

// Elemento nuevo que se deja cargado en el formulario; lo guarda la persona.
export type Propuesta = { capa: string; geometria: TipoGeometria; puntos: Punto[]; valores: Record<string, string> }

export type AccionMapa =
  | { tipo: "capas"; mostrar: string[]; ocultar: string[]; soloEstas: boolean }
  | { tipo: "centrar"; lon: number; lat: number; zoom: number; etiqueta: string }
  // Línea recta entre puntos [lon, lat], ya medida en Django.
  | { tipo: "medicion"; puntos: Punto[]; metros: number; etiqueta: string }
  | { tipo: "dibujo"; etiqueta: string; trazos: Trazo[] }
  | ({ tipo: "alta" } & Propuesta)

export type EventoAsistente =
  | { evento: "estado"; datos: { mensaje: string } }
  | { evento: "texto"; datos: { delta: string } }
  | { evento: "accion"; datos: AccionMapa }
  | { evento: "fin"; datos: { respuesta: string } }
  | { evento: "error"; datos: { mensaje: string } }

export type MensajeChat = {
  id: string
  autor: "usuario" | "asistente"
  texto: string
  // Cambios que el asistente hizo en el mapa al responder.
  acciones: string[]
  error?: string
}
