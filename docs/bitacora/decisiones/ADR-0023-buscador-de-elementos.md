---
id: ADR-0023
titulo: Buscar elementos en las capas activas mediante WFS
estado: aceptada
fecha: 2026-12-03
---

## Contexto

El visor permitía consultar elementos con el cursor sobre el mapa. Se pidió encontrar elementos por sus atributos en cualquiera de las capas activas.

## Opciones consideradas

- Descargar las capas completas y filtrar en el navegador.
- Consultar GeoServer mediante filtros WFS al enviar una búsqueda.

## Decisión

El buscador lee el esquema y filtra los atributos de texto y los valores numéricos. Usa filtros OGC con los nombres de campo del esquema y escapa el texto y los comodines. Busca en todas las capas activas o en una capa elegida. Cada capa devuelve hasta veinte resultados, con aviso para afinar la búsqueda cuando existen más.

## Consecuencias

Las consultas se procesan en GeoServer, con hasta cuatro capas simultáneas y treinta segundos por capa. Al modificar la búsqueda o cerrar el diálogo se cancelan los pedidos pendientes. Los resultados se agrupan por capa y los errores parciales identifican las capas afectadas. La selección muestra el elemento, encuadra su geometría y abre los atributos.
