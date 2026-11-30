---
fecha: 2026-11-30
titulo: Ubicación del chat y mascota del asistente
autor: EmaZaracho
decisiones: [ADR-0019]
---

## Objetivo

Abrir el asistente desde la esquina inferior derecha, ubicar el chat según pautas de experiencia de usuario y usar la mascota del grupo como su logo.

## Trabajo realizado

- Mascota recortada con fondo transparente en `frontend/src/assets/asistente-mascota.png`; se usa en el botón, el encabezado y el saludo.
- Botón flotante, panel acoplado (`panel-asistente.tsx`) y reparto del espacio con el mapa (`asistente-visor.tsx`).
- Márgenes del encuadre proporcionales al mapa.
- El asistente pasa a llamarse **GeOS** en el visor, en sus instrucciones y en la documentación; los nombres del código (`apps/asistente`) no cambian.
- Prueba de navegador de la ubicación en 1440, 900 y 390 px.

## Problemas y soluciones

- Con el panel abajo, las herramientas se cortaban: pasan a otra columna cuando no entran.

## Verificación

- `typecheck`, `check:colores` y Playwright en verde: las 18 pruebas del repositorio, incluida la de ubicación, y una temporal de capturas.
- Capturas revisadas en escritorio, portátil, pantalla angosta y celular en modo oscuro, con DeepSeek simulado.

## Pendientes

- [PENDIENTE] Revisar el diseño con el grupo.
