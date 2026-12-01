---
fecha: 2026-12-01
titulo: Capas editables en el entorno de ejemplo
autor: EmaZaracho
decisiones: [ADR-0018]
---

## Objetivo

Que una instalación nueva pueda agregar elementos también en `localidades` sin editar la configuración a mano.

## Trabajo realizado

- `.env.example`: `GEOSERVER_CAPAS_EDITABLES=elementos_relevados,localidades`, con el aviso de que una carga completa de capas borra lo agregado a las del IGN.

## Problemas y soluciones

- El valor por defecto del código sigue siendo `elementos_relevados` (ADR-0018); cambia solo el ejemplo que se copia a `.env`.

## Verificación

- Cambio de configuración de ejemplo; no se corrieron pruebas de la aplicación.

## Pendientes

- Las instalaciones que ya tienen `.env` tienen que agregar la capa por su cuenta.
