---
id: ADR-0018
titulo: Alta de elementos en capas del IGN habilitadas por configuración
estado: aceptada
fecha: 2026-11-29
---

## Contexto

ADR-0016 limita el alta a `elementos_relevados` y deja intactas las capas del IGN. La consigna a.3 admite las dos opciones ("una creada a tal fin, o una de las del SIG250") y el grupo quiere poder mostrar el alta también sobre una capa oficial. El mecanismo de WFS-T ya permite habilitar capas con `GEOSERVER_CAPAS_EDITABLES`, pero no alcanzaba con agregarlas a la lista:

- Las capas del IGN se cargaron con `-nlt PROMOTE_TO_MULTI`: sus columnas son MultiPoint, MultiLineString o MultiPolygon. Una prueba con una tabla MultiPoint publicada en GeoServer mostró que un `gml:Point` falla en el Insert y un `gml:MultiPoint` se guarda.
- El visor permitía dibujar cualquier tipo de geometría en cualquier capa.
- `localidades` tiene 29 atributos, la mayoría internos del IGN, y su estilo clasifica por `tipo` con valores fijos y sin regla por defecto: con otro valor, el elemento se guarda pero no se dibuja.
- El catálogo mandaba toda capa editable al grupo "Relevamiento propio".

## Opciones consideradas

- Mantener el alta solo en `elementos_relevados` (ADR-0016).
- Habilitar capas del IGN y adaptar el visor a sus columnas multigeometría.
- Recargar las capas del IGN con geometrías simples para que acepten lo que dibuja el visor.

## Decisión

- El visor lee el tipo de geometría de la columna en el `DescribeFeatureType`. Si la capa admite un solo tipo, lo fija y deshabilita los otros; si la columna es multigeometría, convierte lo dibujado antes de armar el WFS-T (`frontend/src/features/admin-visor/ogc.ts`).
- El formulario de alta oculta los atributos técnicos del IGN (los mismos que ya ocultaba la consulta), salvo que la base los exija, y muestra sus nombres legibles. `FORMULARIOS` en `catalogo.ts` agrega campos obligatorios y listas de valores por capa. Para `localidades`, `nombre` y `tipo` son obligatorios y `tipo` se elige entre las clases de su estilo.
- Una capa editable del IGN conserva su grupo del catálogo. La capa elegida por defecto es la primera de `GEOSERVER_CAPAS_EDITABLES`.
- Qué capas se pueden editar sigue siendo configuración de cada instalación. El valor por defecto no cambia (`elementos_relevados`). Django mantiene el control de ADR-0016: solo `Insert` y solo en esas capas.

## Consecuencias

- Habilitar `localidades` se hace en el `.env` (`GEOSERVER_CAPAS_EDITABLES=elementos_relevados,localidades`), sin tocar GeoServer ni PostGIS: la tabla numera sola el `gid`.
- Otra capa del IGN se puede habilitar igual. Si su estilo clasifica por un atributo, conviene sumarla a `FORMULARIOS` con sus valores para que el elemento se dibuje.
- `scripts/cargar_capas_ign.py` recrea las tablas del IGN con `-overwrite`: una carga completa borra los elementos agregados a esas capas. `--solo-publicar` no los toca.
- Los elementos agregados a `localidades` no entran en el análisis de la RN 11 hasta que se vuelva a correr `scripts/analisis_rn11_qgis.py`.
