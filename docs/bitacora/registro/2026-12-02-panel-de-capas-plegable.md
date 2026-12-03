---
fecha: 2026-12-02
titulo: Panel de capas plegable
autor: EmaZaracho
decisiones: []
---

## Objetivo

Poder esconder el panel de capas del visor para trabajar solo con el mapa.

## Trabajo realizado

- En escritorio, **Ocultar capas** (junto a **Agregar**) o la tecla **L** esconden el panel lateral y el mapa ocupa todo el ancho. **Mostrar capas**, arriba de la barra de herramientas del mapa, lo vuelve a abrir.
- El foco pasa al botón que hace lo contrario, y el navegador recuerda la elección (`localStorage`, con respaldo si no está disponible).
- La lista de atajos (**?**) suma la tecla **L**. En pantallas angostas el panel sigue abriéndose desde el botón **Capas**, como antes.

## Problemas y soluciones

- Sin novedades.

## Verificación

- `typecheck`, `check:colores` y las 26 pruebas de Playwright en verde. La nueva prueba oculta el panel, comprueba que el mapa se ensancha y que el estado se mantiene al recargar, y alterna el panel con L.
- Captura temporal con el panel oculto.

## Pendientes

- Ninguno.
