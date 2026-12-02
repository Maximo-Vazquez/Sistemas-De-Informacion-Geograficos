---
id: ADR-0021
titulo: Leyenda accesible a partir del estilo publicado
estado: aceptada
fecha: 2026-12-02
---

## Contexto

El visor mostraba los títulos y las muestras de cada capa dentro de un PNG. Al ampliar el texto o cambiar el tema, las etiquetas conservaban el tamaño y el fondo de la imagen.

## Opciones consideradas

- Mantener en React una copia del catálogo de símbolos y sus clases.
- Leer las reglas del estilo activo a través de la operación WMS `GetLegendGraphic` con el formato `application/json`.

## Decisión

GeoServer define las formas y los colores. React pide la leyenda de la capa cuando la fila se aproxima al área visible y presenta cada clase como texto HTML con una muestra vectorial. Los pictogramas puntuales se definen como polígonos WKT en el SLD. Los trazos superpuestos y las tramas conservan el orden de dibujo. [Leyendas JSON de GeoServer](https://docs.geoserver.org/latest/en/user/services/wms/get_legend_graphic/index.html)

## Consecuencias

La leyenda refleja el estilo publicado en cada espacio de trabajo y reutiliza la respuesta durante la visita. Los cambios de tema se aplican a las etiquetas. Si falla la consulta, la persona puede reintentar desde la fila. Los tipos de símbolo externos que el visor aún no sabe representar conservan el nombre de la clase.
