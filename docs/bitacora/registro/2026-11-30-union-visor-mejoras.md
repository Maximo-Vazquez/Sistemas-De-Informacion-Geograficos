---
fecha: 2026-11-30
titulo: Unión de GeOS con las mejoras del visor
autor: EmaZaracho
decisiones: [ADR-0018, ADR-0019]
---

## Objetivo

Unir `feature/visor-mejoras` (alta en capas del IGN y carga de varias capas desde el catálogo) con `zaracho-playground`.

## Trabajo realizado

- Unión con un commit de merge. El código se unió sin conflictos.
- `preparar_elemento` permite elegir la capa entre las de `GEOSERVER_CAPAS_EDITABLES`, respeta la geometría única de las capas del IGN y avisa qué campos faltan completar.
- Las instrucciones de GeOS listan las capas donde se puede cargar.

## Problemas y soluciones

- Las dos ramas usaban ADR-0018 y la versión 0.15.0: las decisiones de GeOS pasaron a ADR-0019 y ADR-0020, y sus versiones a 0.16.0 y 0.17.0.
- Conflictos en `README.md`, `documento.yaml` y `bitacora.md`: se conservaron los dos lados y se regeneró la bitácora.

## Verificación

- `ruff check .`, 66 tests de Django, `makemigrations --check`, `typecheck` y `check:colores` en verde.
- Playwright con `localidades` habilitada: las 19 pruebas del repositorio y una temporal de GeOS sobre esa capa, en verde. La cantidad de localidades y de elementos relevados quedó igual que antes.
- No se hicieron preguntas a DeepSeek real después de la unión.

## Pendientes

- [PENDIENTE] Probar con DeepSeek real el alta desde GeOS en una capa del IGN.
- Nota: los commits anteriores a la unión citan ADR-0018 para GeOS; corresponde al actual ADR-0019.
