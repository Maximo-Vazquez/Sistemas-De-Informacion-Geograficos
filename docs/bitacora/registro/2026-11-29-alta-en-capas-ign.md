---
fecha: 2026-11-29
titulo: Entorno local actualizado y alta de elementos en capas del IGN
autor: Asistencia técnica del proyecto
decisiones: [ADR-0018]
---

## Objetivo

Levantar `develop` en una instalación que venía de la versión con `gisdb`, y permitir el alta de elementos en una capa del IGN (`localidades`) además de `elementos_relevados`.

## Trabajo realizado

- Se cargaron las 47 capas en el servicio `postgis` con `scripts/cargar_capas_ign.py`, se corrió `scripts/analisis_rn11_qgis.py` con QGIS 4.2.3 y se publicaron sus capas con `scripts/publicar_analisis_rn11.py`. Los resultados coinciden con ADR-0017: 172,39 km, 360.983 habitantes hasta 10 km, 26.080 de 10 a 20 km y 21 puentes.
- El visor fija el tipo de geometría según la columna de la capa y convierte a multigeometría antes del WFS-T (`ogc.ts`, `ui/panel-agregar.tsx`).
- El formulario de alta oculta los atributos técnicos del IGN y usa los nombres legibles del catálogo. `FORMULARIOS` en `catalogo.ts` hace obligatorios `nombre` y `tipo` en `localidades` y ofrece `tipo` como lista con las clases de su estilo.
- Una capa editable del IGN conserva su grupo en el catálogo, y la capa elegida por defecto para el alta es la primera de `GEOSERVER_CAPAS_EDITABLES`.
- Nueva prueba e2e `agrega una localidad a una capa del IGN habilitada`: elige Localidades, verifica que solo admite puntos y que no aparecen atributos técnicos, exige `tipo`, guarda y comprueba en PostGIS que quedó `Localidad MULTIPOINT`. Borra su elemento al terminar. Se saltea si `localidades` no está habilitada, como en CI.
- Pasaron `pnpm --dir frontend typecheck`, `check:colores` y las 7 pruebas de `e2e/pruebas/visor.spec.ts` contra el GeoServer y el PostGIS locales, con `localidades` habilitada.

## Problemas y soluciones

- `runserver` quedaba colgado sin mensajes en `migrate`. Con `DB_HOST=localhost`, Windows prueba primero `::1`; Compose publica los puertos solo en `127.0.0.1` y psycopg no tiene tiempo de espera. Se resolvió con `DB_HOST=127.0.0.1` en el `.env`.
- El visor no listaba capas. El volumen `datos_geoserver` de la versión anterior tenía las 47 capas en el almacén `sig_ign2011` (host `gisdb`, que ya no existe), y la publicación en el almacén nuevo `sig_ign` devolvía 500 porque los nombres estaban ocupados. Se borró ese almacén (`DELETE /rest/workspaces/ign/datastores/sig_ign2011?recurse=true`) y se republicó con `cargar_capas_ign.py --solo-publicar`.
- Se probó en una tabla temporal MultiPoint que GeoServer rechaza un `gml:Point` en el Insert y acepta un `gml:MultiPoint` (ADR-0018). La tabla y su capa se borraron después de la prueba.
- Las pruebas e2e necesitaban la versión de Chromium de la Playwright instalada; se instaló con `pnpm --dir e2e instalar-navegadores`.

## Pendientes

- Quien actualice desde la versión con `gisdb` tiene que borrar el almacén `sig_ign2011` de GeoServer antes de publicar; si no, el visor queda sin capas.
- No se probó el alta en otras capas del IGN ni con líneas o polígonos sobre columnas multigeometría.
