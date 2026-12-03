---
fecha: 2026-12-03
titulo: Marca persistente del resultado del buscador
autor: Asistencia técnica del proyecto
decisiones: []
---

## Objetivo

Mantener visible en el mapa el elemento elegido en el buscador después de cerrar su panel de detalle.

## Trabajo realizado

- En `visor-page.tsx`, la marca del resultado y el panel de detalle tienen estados separados. Cerrar el panel ya no borra la marca.
- La marca se quita al hacer otra consulta, al cambiar de herramienta o con Esc. Si el panel está abierto, Esc solo lo cierra.
- El resultado se dibuja con halo, como un elemento seleccionado.
- Se verificaron TypeScript, compilación y control de colores.

## Problemas y soluciones

- La marca dependía del estado que abría el panel: al cerrarlo, el mapa quedaba sin el elemento encontrado.

## Pendientes

- Probar el comportamiento en el navegador y en las pruebas e2e del visor.
