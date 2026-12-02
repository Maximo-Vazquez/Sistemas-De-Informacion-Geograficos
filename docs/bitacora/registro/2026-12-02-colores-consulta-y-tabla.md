---
fecha: 2026-12-02
titulo: Colores en los resultados de la consulta y alto ajustable de la tabla
autor: Asistencia técnica del proyecto
decisiones: []
---

## Objetivo

Distinguir en el mapa los elementos que devuelve una consulta y permitir repartir el alto entre el mapa y la tabla de atributos.

## Trabajo realizado

- La consulta por punto pinta cada elemento encontrado con un color distinto. En una intersección de la red vial, cada uno de los cuatro tramos se ve en su color. El globo muestra junto a la capa un punto del color del elemento que describe, y el elemento seleccionado se dibuja más grueso y con halo.
- La consulta por área usa un color por capa, porque devuelve decenas de elementos. Cada pestaña de la tabla de atributos lleva el punto del color de su capa.
- Los colores salen de los tokens `chart-1` a `chart-5` del tema, con variantes claras y oscuras. `mapa/colores-consulta.ts` concentra la paleta para el mapa (tokens) y para el globo y la tabla (clases de Tailwind).
- El mapa y la tabla de atributos están en un grupo de paneles redimensionable (`components/ui/resizable`). La manija entre ambos cambia el reparto con el mouse o con el teclado. La tabla ocupa entre el 15 % y el 75 % del alto. El panel del mapa no se desmonta al abrir o cerrar la tabla, así OpenLayers conserva su vista.
- En el GeoServer local se desactivó "Loose bbox" del almacén `sig_ign`. La consulta por área devolvía provincias que el rectángulo no tocaba (Corrientes o Formosa al seleccionar cerca de Resistencia), porque comparaba solo los rectángulos envolventes. Con el cambio, GeoServer coincide con `ST_Intersects` de PostGIS.
- Pasaron el chequeo de tipos de TypeScript, `check:colores` y la compilación del frontend.

## Problemas y soluciones

- En la consulta por punto, los cuatro tramos de un cruce son un resultado correcto: la capa `red_vial` corta los caminos en cada intersección y los cuatro llegan al punto consultado. Los colores permiten diferenciarlos.

## Pendientes

- [PENDIENTE] Agregar `"Loose bbox": "false"` a los parámetros del almacén en `scripts/cargar_capas_ign.py` y explicar cómo desactivarlo en las instalaciones existentes. Por ahora el arreglo está solo en un GeoServer local.
- [PENDIENTE] Decidir con el equipo si la consulta por punto descarta los polígonos que contienen el clic, como la provincia, cuando también toca puntos o líneas.
- El ámbar (`chart-4`) se parece al naranja de la red vial. Si se confunden, conviene cambiar el orden de la paleta.
- No se ejecutaron las pruebas Playwright.
