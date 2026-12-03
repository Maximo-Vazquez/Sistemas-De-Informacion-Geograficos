---
id: ADR-0022
titulo: Una capa de relevamiento por tipo de geometría
estado: aceptada
fecha: 2026-12-02
---

## Contexto

ADR-0016 creó una sola capa editable, `elementos_relevados`, con geometría genérica: puntos, líneas y polígonos convivían en la misma tabla. La cátedra indicó que cada tipo de geometría relevado debe ir en su propia capa. Además, cambiar de geometría con un elemento a medio dibujar lo descartaba sin aviso.

## Opciones consideradas

- Mantener la tabla única y separar los tipos solo en el estilo.
- Una tabla y una capa publicada por tipo de geometría, con la columna `geom` tipada.

## Decisión

El relevamiento propio usa tres capas en PostGIS y GeoServer: `elementos_relevados_punto` (Point), `elementos_relevados_linea` (LineString) y `elementos_relevados_poligono` (Polygon), con los mismos campos que antes y un estilo cada una (`geoserver/estilos/visor_<capa>.sld`). `scripts/cargar_capas_ign.py` las crea. Si encuentra la tabla anterior, pasa cada elemento (o cada parte, si era múltiple) a la tabla de su tipo, la borra y despublica la capa.

En **Agregar elemento**, la geometría elegida decide la capa del relevamiento propio. Mientras haya un elemento en curso (con el trazo empezado o dibujado sin guardar), no se puede cambiar la geometría ni la capa: primero hay que guardarlo o descartarlo. GeOS respeta la misma regla: elige la capa según la geometría y no reemplaza un elemento en curso.

## Consecuencias

- `GEOSERVER_CAPAS_EDITABLES` lista las tres capas por defecto; cada instalación tiene que actualizar su `.env` si lo había cambiado (por ejemplo, para sumar `localidades`).
- PostGIS rechaza una geometría de otro tipo en cada tabla, así que la separación no depende solo del visor.
- La leyenda y la consulta muestran tres capas en el grupo **Relevamiento propio**.
