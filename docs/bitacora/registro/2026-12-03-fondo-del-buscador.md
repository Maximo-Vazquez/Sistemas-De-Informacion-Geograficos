---
fecha: 2026-12-03
titulo: Fondo opaco del botón del buscador
autor: Asistencia técnica del proyecto
decisiones: []
---

## Objetivo

Evitar que el botón del buscador se vuelva transparente sobre el mapa.

## Trabajo realizado

- En `buscador-elementos.tsx`, el botón usa `bg-accent` (opaco) al pasar el puntero y con el diálogo abierto, en tema claro y oscuro.
- La variante compartida `outline-primary` no cambió: en el resto de la aplicación se usa sobre fondos lisos.
- Se verificaron TypeScript, compilación, control de colores y la prueba de navegador del buscador.

## Problemas y soluciones

- El hover de `outline-primary` aplica `bg-primary/5`, un fondo casi transparente que reemplazaba al `bg-background` del botón y dejaba ver el mapa.

## Pendientes

- La prueba "agrega un punto con atributos a la capa editable" sigue fallando: el panel de Agregar elemento tapa el punto donde hace clic. Viene del cambio de ubicación del botón del buscador.
