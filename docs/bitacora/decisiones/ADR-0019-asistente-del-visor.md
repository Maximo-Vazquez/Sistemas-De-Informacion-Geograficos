---
id: ADR-0019
titulo: Asistente conversacional del visor con DeepSeek
estado: aceptada
fecha: 2026-11-29
---

## Contexto

El grupo quiere sumar un chat que use las herramientas del visor: mostrar capas, ir a un lugar y consultar los datos. La consigna del TPI no lo exige. El equipo ya tenía un chat con llamadas a herramientas en su proyecto `chatbotOperativa` (Django y DeepSeek).

## Opciones consideradas

- Claude con Managed Agents o con la Messages API.
- Reutilizar la base de `chatbotOperativa`: DeepSeek con el SDK de OpenAI, ciclo de herramientas y streaming.
- Para las acciones del mapa: pausar el ciclo hasta que el navegador responda, o validar en Django y enviar la acción por el mismo streaming sin esperar respuesta.

## Decisión

- Se adapta la base de `chatbotOperativa` en la app `apps/asistente`, con DeepSeek (`openai` 3.60.0). La clave va en `DEEPSEEK_API_KEY` del `.env` y nunca llega al navegador.
- Diez herramientas: `activar_capas`, `ir_a_lugar`, `analisis_rn11`, `consultar_elementos`, `medir_distancia`, `elementos_a_distancia`, `mas_cercano`, `cruces_con_ruta`, `largo_en_chaco` y `preparar_elemento`.
- Los análisis espaciales son consultas fijas de PostGIS en POSGAR 2007 faja 5 (como ADR-0017). El modelo elige la herramienta y sus parámetros; no escribe SQL.
- El alta desde el chat solo completa el formulario del visor: se guarda cuando la persona aprieta **Guardar elemento**, por la transacción WFS-T existente (ADR-0016).
- La distancia se calcula en Django sobre la esfera, como en la herramienta manual (`ol/sphere`), para que el chat y el mapa muestren el mismo número.
- Django valida cada llamada y consulta PostGIS en modo de solo lectura, con parámetros y con las tablas limitadas al catálogo de capas.
- Las acciones del mapa viajan como eventos del streaming y el navegador las aplica. El modelo no recibe confirmación del mapa.
- El asistente no guarda, edita ni borra elementos. Las distancias son en línea recta, no por camino.
- El chat se rehace en React con los componentes del proyecto. La conversación (8 intercambios como máximo) se guarda en la sesión.

## Consecuencias

- Los mensajes, el catálogo de capas y los resultados de las consultas se envían a DeepSeek, un servicio externo y pago.
- Cualquier cuenta de Google que entre a Administración puede usar el chat y consumir saldo. Si se publica la aplicación, hay que restringirlo.
- Las respuestas pueden tener errores: el panel lo avisa y los datos se contrastan con el panel y el visor.
- Para sumar una herramienta se crea su módulo en `apps/asistente/herramientas/` y se agrega al registro.
