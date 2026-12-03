// Movimientos del mapa (centrar, encuadrar, zoom): sin animación si el sistema pide reducir el movimiento.
export const reducirMovimiento = () =>
  typeof window !== "undefined" && window.matchMedia("(prefers-reduced-motion: reduce)").matches

export const duracion = (ms: number) => (reducirMovimiento() ? 0 : ms)
