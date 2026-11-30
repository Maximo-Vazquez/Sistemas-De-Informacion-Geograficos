---
id: ADR-0020
titulo: Ubicación del chat del asistente en el visor
estado: aceptada
fecha: 2026-11-30
---

## Contexto

El chat flotante tapaba parte del mapa, donde el asistente dibuja sus resultados, y su botón estaba mezclado con las herramientas. El grupo pidió abrirlo desde la esquina inferior derecha y ubicar el chat según pautas de experiencia de usuario.

Pautas consultadas:

- La esquina inferior derecha es la convención para abrir un chat (guías de proveedores, no son estudios): <https://www.zoho.com/academy/e-commerce/ecommerce-ux/best-practices-live-chat.html>
- Nielsen Norman Group: una sola entrada al chat, conservar la conversación, preguntas sugeridas, permitir agrandar la ventana y no desplazar la vista hasta el final de una respuesta que llega: <https://www.nngroup.com/articles/ai-chatbots-design-guidelines/>
- WCAG 2.2, 2.4.11: un panel no modal no debe ocultar lo que tiene el foco; puede desplazar el contenido o cerrarse con Esc: <https://www.w3.org/WAI/WCAG22/Understanding/focus-not-obscured-minimum.html>
- WCAG 2.2, 2.5.8: objetivos táctiles de 24 × 24 px como mínimo: <https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum.html>
- Las hojas laterales suelen pasar a hojas inferiores en celulares: <https://material.io/components/sheets-side>

## Opciones consideradas

- Ventana flotante sobre el mapa, anclada a la esquina.
- Panel acoplado que achica el mapa.
- Pantalla completa.

## Decisión

- Botón flotante con la mascota en la esquina inferior derecha del mapa, como única entrada.
- Panel acoplado y no modal: columna derecha si el área del visor mide 42 rem o más; mitad inferior si es más angosta. El mapa se achica, no queda tapado.
- Botón para ampliar el panel, cierre con **Esc** y devolución del foco al botón.
- Cada pregunta queda arriba de la lista y la respuesta se lee desde su comienzo.
- La barra de estado y los paneles de las herramientas dejan libre la esquina.

## Consecuencias

- Los resultados del asistente se ven mientras se conversa.
- Con el panel abierto el mapa es más chico; en pantallas bajas los controles pasan a dos columnas.
- En celulares el mapa queda en la mitad superior.
- No se hicieron pruebas con usuarios.
