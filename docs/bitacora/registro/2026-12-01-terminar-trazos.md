---
fecha: 2026-12-01
titulo: Botón para terminar líneas y polígonos
autor: EmaZaracho
decisiones: []
---

## Objetivo

Que el alta de líneas y polígonos tenga un control visible para terminar el trazo: antes solo se terminaba con doble clic.

## Trabajo realizado

- `use-dibujo.ts`: cuenta los puntos marcados y expone `trazo` con `terminar` y `quitarUltimo`. **Enter** termina y **Retroceso** quita el último punto.
- `panel-agregar.tsx`: mientras se marca una línea o un polígono muestra cuántos puntos van, cuántos faltan (2 para la línea, 3 para el polígono) y los botones **Terminar** y **Quitar último punto**. La ayuda del panel menciona las tres formas de terminar.
- Prueba de navegador `termina una línea y un polígono con el botón Terminar` en `e2e/pruebas/visor.spec.ts`.

## Problemas y soluciones

- El primer clic de un polígono no actualizaba el contador porque el boceto trae el primer punto repetido hasta que se mueve el puntero: se cuenta como un punto.

## Verificación

- `typecheck`, `check:colores` y las 20 pruebas de Playwright del repositorio en verde, más una temporal de capturas.
- Revisado en el navegador con un polígono a medio marcar.

## Pendientes

- No se probó con pantalla táctil.
