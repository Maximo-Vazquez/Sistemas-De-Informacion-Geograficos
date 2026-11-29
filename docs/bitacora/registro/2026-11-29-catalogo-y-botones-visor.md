---
fecha: 2026-11-29
titulo: Agregar varias capas desde el catálogo y botones de la librería
autor: Asistencia técnica del proyecto
decisiones: []
---

## Objetivo

Agilizar la carga de capas en el visor y reemplazar los botones del visor escritos con HTML por el componente de la librería.

## Trabajo realizado

- El catálogo **Agregar capas** suma la opción "Agregar todas las capas" y, en cada grupo con más de una capa, "Agregar las N capas del grupo". Si esas capas ya están en el mapa, la opción pasa a quitarlas (`ui/catalogo-capas.tsx`).
- Las capas agregadas en bloque usan la función `agregar` de `use-capas-activas.ts`, que ubica cada una según su geometría: puntos arriba, líneas en el medio y superficies abajo (`ui/panel-capas.tsx`).
- La manija para arrastrar y el título que despliega la leyenda en cada fila de capa (`ui/fila-capa.tsx`) usan `Button`. También el nombre del elemento en la tabla de atributos (`ui/tabla-atributos.tsx`). El único botón HTML que queda en el visor es el `submit` oculto del formulario de alta, que permite enviarlo con Enter.
- Pasaron el chequeo de tipos de TypeScript, `check:colores` y la compilación del frontend. Un integrante comprobó en el navegador el catálogo, el arrastre de capas, la leyenda y la tabla.

## Problemas y soluciones

- El visor de `develop` no tiene mapa de fondo: `mapa/use-mapa.ts` no agrega una capa base, y sin `provincias` el mapa queda gris. No hay una decisión registrada que lo retire. Se dejó para decidir con el equipo.

## Pendientes

- [PENDIENTE] Definir con el equipo el mapa de fondo (Argenmap claro y oscuro, y un selector de fondo).
- Propuestas de diseño para charlar: indicador de carga de las capas WMS, aviso de escala para capas pesadas, ícono de geometría en cada capa, plegar todas las leyendas, "quitar todas" en el panel lateral, mini-mapa de ubicación y exportación del mapa.
- Con todas las capas activas, cada movimiento del mapa pide 48 imágenes WMS. Conviene preferir los grupos.
- No se ejecutaron las pruebas Playwright.
