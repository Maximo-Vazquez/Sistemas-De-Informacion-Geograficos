---
fecha: 2026-12-03
titulo: Búsqueda de elementos en capas activas
autor: Asistencia técnica del proyecto
decisiones: [ADR-0023]
---

## Objetivo

Encontrar y ubicar elementos de las capas activas mediante sus atributos.

## Trabajo realizado

- Se agregó el botón Buscar elementos en la barra del mapa y un diálogo con filtro por capa.
- Se implementó la consulta WFS por atributos de texto y valores numéricos, con límites por capa, cancelación y errores parciales.
- Al elegir un resultado se muestra su capa, se resalta la geometría, se ajusta el encuadre y se abre el detalle de atributos existente.
- Pasaron la compilación TypeScript, el build y el control de colores.
- Se probó en Chrome contra GeoServer local, en claro, oscuro y tamaño móvil. Se verificaron búsquedas en varias capas, selección, detalle, límite de veinte resultados y caracteres especiales. Las capturas están en la carpeta local de capturas del buscador.
- Se agregó una prueba al conjunto del visor para buscar una localidad activa y abrir sus atributos.

## Problemas y soluciones

- La etiqueta del selector de capa se vinculó mediante identificador para que el nombre accesible sea estable.

## Pendientes

- Evaluar búsquedas por equivalencia de acentos. Actualmente se ignora la diferencia entre mayúsculas y minúsculas.
