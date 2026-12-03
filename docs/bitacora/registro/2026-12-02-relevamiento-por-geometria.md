---
fecha: 2026-12-02
titulo: Relevamiento en una capa por tipo de geometría
autor: EmaZaracho
decisiones: [ADR-0022]
---

## Objetivo

Cumplir la indicación de la cátedra: cada geometría relevada (punto, línea o polígono) va en su propia capa, y no se puede relevar otra geometría hasta terminar el elemento en curso.

## Trabajo realizado

- `cargar_capas_ign.py` crea `elementos_relevados_punto`, `_linea` y `_poligono` con la geometría tipada, pasa los elementos de la tabla única anterior a la de su tipo y la despublica. Un estilo por capa en `geoserver/estilos/`.
- `GEOSERVER_CAPAS_EDITABLES` lista las tres capas por defecto (configuración y `.env.example`).
- **Agregar elemento:** la geometría elige la capa del relevamiento propio. Con un elemento en curso, las otras geometrías y el selector de capa quedan bloqueados, con un aviso, hasta guardarlo o descartarlo.
- GeOS elige la capa según la geometría y no reemplaza un elemento en curso: avisa en el chat que primero hay que terminarlo.

## Problemas y soluciones

- Las pruebas de Django fallaban al correrlas con la configuración local (con PostGIS y la clave de DeepSeek activos): se corren con `--settings=config.settings.test`.

## Verificación

- El pase de datos se probó dentro de una transacción deshecha: un punto, una línea, un polígono y un multipunto terminaron en 3, 1 y 1 elementos por tabla.
- `cargar_capas_ign.py --solo-publicar` publicó las tres capas con su estilo y despublicó la anterior (estaba vacía). WFS describe cada `geom` con su tipo.
- 71 pruebas de Django (una nueva: la geometría elige la capa) y las 25 de Playwright en verde. Dos nuevas: una línea se guarda en su capa, y GeOS no reemplaza un elemento en curso. Además, la prueba de Terminar comprueba el bloqueo.

## Pendientes

- Cada integrante tiene que correr `python scripts/cargar_capas_ign.py --solo-publicar` y actualizar `GEOSERVER_CAPAS_EDITABLES` en su `.env`.
