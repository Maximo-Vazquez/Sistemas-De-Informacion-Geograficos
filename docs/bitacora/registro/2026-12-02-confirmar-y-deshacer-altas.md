---
fecha: 2026-12-02
titulo: Confirmación y Deshacer en el alta de elementos
autor: EmaZaracho
decisiones: [ADR-0016, ADR-0018]
---

## Objetivo

Corregir los dos problemas críticos de la auditoría de UX (`reviews/audit-as-ux-eng.md`): terminar líneas y polígonos sin depender del doble clic, y poder corregir un elemento guardado por error.

## Trabajo realizado

- Se trajeron a `estilos` los botones **Terminar** y **Quitar último punto** (registro 2026-12-01).
- Antes de guardar en una capa del IGN, el visor pide confirmación con el nombre del elemento y la capa (`ui/confirmar-alta.tsx`). La capa propia `elementos_relevados` no la pide.
- El aviso de guardado ofrece **Deshacer** durante 10 segundos. Django recuerda en la sesión los identificadores que GeoServer devolvió al insertar y solo acepta deshacer esos (`apps/administracion/altas.py`, ruta `visor/transaccion/deshacer/`). El navegador nunca manda un borrado: Django arma la transacción. Se mantiene el control de ADR-0016 para las inserciones.
- Si la sesión venció, guardar avisa "La sesión venció…" en lugar de "No se pudo guardar (200)".
- Pruebas de Django del deshacer (sesión, identificadores inválidos, error de GeoServer) y prueba de navegador que guarda y deshace un punto.

## Problemas y soluciones

- Conflicto de versiones de la bitácora con `estilos` (0.19.0): los botones pasaron a 0.19.1 y este cambio a 0.20.0.

## Verificación

- `ruff check .`, 70 tests de Django, `typecheck`, `check:colores` y 20 pruebas de Playwright en verde, con `localidades` habilitada; más una prueba temporal de la confirmación.
- Inserción y deshacer contra el GeoServer local con el código de `altas.py`: el elemento se creó y se borró.
- Las cantidades de `localidades` y `elementos_relevados` quedaron iguales después de las pruebas.

## Pendientes

- Pasados los 10 segundos, un elemento solo se corrige desde la base de datos.
