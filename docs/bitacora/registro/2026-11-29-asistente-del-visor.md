---
fecha: 2026-11-29
titulo: Asistente conversacional del visor
autor: EmaZaracho
decisiones: [ADR-0018]
---

## Objetivo

Agregar al visor un chat que use sus herramientas, a partir del chat del proyecto `chatbotOperativa` del equipo.

## Trabajo realizado

- App `apps/asistente`: ciclo de herramientas con streaming (SSE), conexión con DeepSeek, cuatro herramientas y conversación en la sesión. Rutas en `/administracion/visor/asistente/`.
- `apps/administracion/postgis.py`: consultas con parámetros y tiempo máximo de 15 s.
- Visor: botón **Asistente** en la columna de herramientas y panel de chat en `frontend/src/features/admin-visor/asistente/`. Aplica las acciones de capas y de centrado.
- Variables `DEEPSEEK_API_KEY`, `DEEPSEEK_MODEL` y `DEEPSEEK_BASE_URL` en `.env.example`; dependencia `openai` en `requirements.txt`.
- Pruebas: `apps/asistente/tests.py` y `e2e/pruebas/asistente.spec.ts`.
- Quinta herramienta, `medir_distancia`: mide en línea recta entre 2 a 6 localidades y dibuja la línea en la herramienta **Medir distancia**.
- La búsqueda de localidades compara la provincia sin tildes ni mayúsculas.
- Cuatro herramientas espaciales (`elementos_a_distancia`, `mas_cercano`, `cruces_con_ruta` y `largo_en_chaco`) en `apps/asistente/selectors_espaciales.py`, con una capa propia en el mapa para resaltar los resultados.
- `preparar_elemento`: completa el formulario de **Agregar elemento** sin guardar.
- Las búsquedas por distancia y cercanía filtran por nombre o tipo y devuelven el tipo: el modelo había afirmado que la capa de seguridad no distinguía comisarías, y hay una en el Chaco (a 398,8 km de Villa Ángela).
- Control contra el análisis de QGIS: RN 11 de 172,39 km, 360.983 habitantes a 10 km, 387.063 a 20 km y 20 cursos de agua que cruzan la traza (en 21 puntos).
- En las preguntas reales, el modelo sacó conclusiones sobre una capa a partir de pocos resultados: se ajustó la instrucción para que no lo haga.
- El panel de medición decía calcular sobre el elipsoide WGS84; el texto ahora indica la esfera que usa `ol/sphere`.

## Problemas y soluciones

- En pantallas angostas el panel se salía del mapa: el panel flotante ahora respeta el ancho disponible.
- El botón flotante a la derecha tapaba **Guardar elemento**: pasó a la columna de herramientas.
- Las pruebas de navegador pedían una versión de Chromium no instalada: se corrieron con el Chrome instalado mediante una configuración temporal que no se versiona.

## Verificación

- `ruff check .`, 62 tests de Django, `typecheck` y `check:colores` en verde. Playwright: 17 pruebas del repositorio en verde, más un recorrido temporal con DeepSeek simulado que guardó y borró un elemento de prueba.
- Herramientas probadas contra el PostGIS local. Recorrido completo (navegador, Django, SDK y PostGIS) con un DeepSeek simulado.
- Con la clave cargada, DeepSeek no ofrecía `deepseek-v4-flash`: se cambió el modelo a `deepseek-flash`.
- Preguntas reales verificadas: obra de la RN 11 (360.983 habitantes hasta 10 km) y distancias de Resistencia a Corrientes (16,71 km) y a Sáenz Peña (161,64 km).
- El grupo confirmó que el asistente funciona en el visor antes de sumar la medición.

## Pendientes

- [PENDIENTE] Decidir con el grupo si el asistente se incluye en la entrega.
- Los polígonos de departamentos no están en las capas: no se puede contar por departamento.
