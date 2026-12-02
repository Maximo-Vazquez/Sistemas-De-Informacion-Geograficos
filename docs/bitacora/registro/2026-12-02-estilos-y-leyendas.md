---
fecha: 2026-12-02
titulo: Pictogramas y leyendas de las capas del visor
autor: Asistencia técnica del proyecto
decisiones: [ADR-0021]
---

## Objetivo

Reconocer los elementos por su forma en el mapa y leer la clasificación de cada capa en el panel del visor.

## Trabajo realizado

- Se ajustaron los estilos de las 47 capas IGN, la capa de relevamientos y los cuatro resultados de la RN 11. Educación usa un libro abierto, salud una cruz, seguridad un escudo y aeropuertos un avión. Los caminos tienen trazos distintos. Los cultivos y humedales tienen tramas orientadas.
- El panel lee las reglas WMS en JSON. Cada fila expone su nombre como texto y dibuja su muestra con los colores, contornos, guiones y rellenos que informa GeoServer.
- Los dos scripts de publicación aceptan `--solo-estilos` para actualizar la cartografía de capas existentes.
- Se probaron los 52 SLD (73 reglas) con pedidos WMS al GeoServer 2.27.2 local. Se comprobaron cuatro mapas centrados en entidades reales de educación, salud, puentes y aeropuertos. Las consultas usaron estilos temporales por petición.
- Se verificaron el catálogo, las clases, el reintento y los símbolos en Chrome con el frontend compilado. Se tomaron capturas del panel en claro, oscuro y tamaño móvil. Pasaron los 66 tests de Django con SQLite en memoria, Ruff, TypeScript, el build y el control de colores.

## Problemas y soluciones

- La primera prueba de renderizado mostró pictogramas invertidos. Se corrigió la conversión entre el eje vertical de la cuadrícula de diseño y el de GeoServer y se repitió la verificación.
- El espacio local contiene 48 capas y carece de las tablas publicadas del análisis RN 11. Se validaron los cuatro estilos de análisis contra capas publicadas de geometría equivalente.

## Pendientes

- Revisar la representación del análisis sobre sus cuatro capas en una instalación donde estén publicadas.
