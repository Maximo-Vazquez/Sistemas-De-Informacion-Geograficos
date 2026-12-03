---
fecha: 2026-12-02
titulo: Mejoras de UX y UI del visor
autor: EmaZaracho
decisiones: []
---

## Objetivo

Aplicar las cinco mejoras priorizadas a partir de las auditorías de UX y de diseño (`reviews/`).

## Trabajo realizado

- El tema rápido **Obra RN 11** encuadra la obra (extensión de las áreas de 20 km) en lugar de dejarla en el borde del mapa.
- Con la preferencia del sistema de reducir el movimiento, los encuadres, centrados y zoom del mapa son inmediatos (`mapa/movimiento.ts`) y el globo del inicio no gira.
- Halo blanco en los símbolos que se perdían en el modo oscuro: puentes de la RN 11 (contorno más grueso) y límites de provincias y del país. Se volvieron a publicar los estilos con `cargar_capas_ign.py --solo-estilos` y `publicar_analisis_rn11.py`.
- GeOS ofrece **Reintentar** en el último mensaje con error y reenvía la pregunta sin duplicarla.
- Atajos: **?** abre la lista (`ui/atajos.tsx`), **G** abre GeOS, y el panel de capas tiene un enlace a la lista. Los atajos pasaron a `herramientas/use-atajos.ts`.

## Problemas y soluciones

- Sin novedades.

## Verificación

- `ruff check .`, `typecheck`, `check:colores` y las 23 pruebas de Playwright del repositorio en verde (tres nuevas: encuadre del tema, atajos y reintento), más dos temporales que comprobaron el movimiento reducido y tomaron capturas.
- Con movimiento reducido, el globo del inicio quedó igual en dos capturas separadas 1,5 s; sin la preferencia, cambió.
- Capturas en modo oscuro de la obra con los halos nuevos y de la lista de atajos.

## Pendientes

- Los estilos nuevos de las capas solo se ven en cada GeoServer después de volver a publicarlos.
