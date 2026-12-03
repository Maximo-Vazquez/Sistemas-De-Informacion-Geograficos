# Visor SIG Chaco

Aplicación web del Trabajo Práctico Integrador de Sistemas de Información Geográfica (UTN FRRe, 2026): capas del SIG IGN 250 sobre PostGIS, servicios WMS/WFS y un visor web, más el análisis de la Ruta Nacional 11 en el Chaco. La consigna está en [docs/tpi/practico.pdf](docs/tpi/practico.pdf).

El proyecto se ejecuta localmente. El visor incluye consultas por punto y rectángulo, medición de distancias y alta de elementos con geometría y atributos. La instalación puede cargar las 47 capas del IGN en PostGIS y publicarlas en GeoServer. Los cálculos del panel para la RN 11 siguen pendientes. El avance está en la [bitácora técnica](docs/bitacora/salida/bitacora.md).

## Primer inicio

Requisitos: Python 3.13, Node 24 con pnpm 10 (`corepack enable`) y Docker.

```powershell
git clone --branch develop https://github.com/Maximo-Vazquez/Sistemas-De-Informacion-Geograficos.git GIS
cd GIS
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
copy .env.example .env            # completar la base y GOOGLE_CLIENT_ID / GOOGLE_CLIENT_SECRET
docker compose up -d db postgis geoserver
.venv\Scripts\python scripts\cargar_capas_ign.py   # solo la primera vez; necesita docs/tpi/sig_ign.zip
.venv\Scripts\python manage.py migrate
pnpm --dir frontend install
$env:VITE_OUTPUT_DIR="../static/frontend"; pnpm --dir frontend exec vite build
.venv\Scripts\python manage.py runserver
```

Abrí http://localhost:8000. Para el login con Google, registrá `http://localhost:8000/accounts/google/login/callback/` como URI de redirección en las credenciales OAuth. Cualquier cuenta de Google que inicie sesión accede a Administración.

Para seguir con Google y volver al visor: http://localhost:8000/accounts/google/login/?next=/administracion/visor/.

### Agregar elementos al mapa

1. Entrá a **Administración → Visor** y elegí **Agregar elemento** en la barra del mapa.
2. Elegí la geometría: **Punto**, **Línea** o **Polígono**. Cada una se guarda en su propia capa de **Relevamiento propio** (ADR-0022). Mientras haya un elemento sin guardar o descartar, no se puede cambiar de geometría ni de capa. Hacé clic para ubicar un punto. Para una línea (mínimo 2 puntos) o un polígono (mínimo 3), marcá los vértices con un clic cada uno y terminá con el botón **Terminar**, con **Enter** o con doble clic. **Quitar último punto** o **Retroceso** deshace el último vértice.
3. Completá **Nombre** y, si querés, **Categoría** y **Descripción**. Elegí **Guardar elemento**.
4. Si la capa es del IGN (por ejemplo **Localidades**), el visor pide confirmación antes de guardar. El elemento aparece en la capa al guardar y el aviso ofrece **Deshacer** durante unos segundos. Usá **Consultar punto** o **Consultar área** para ver sus atributos.

El visor arma una transacción WFS-T y la envía a Django, que solo acepta inserciones en las capas de `GEOSERVER_CAPAS_EDITABLES` y la reenvía a GeoServer con sus credenciales (ADR-0016). El elemento se guarda en la tabla de su geometría en PostGIS: `elementos_relevados_punto`, `elementos_relevados_linea` o `elementos_relevados_poligono`.

También se pueden agregar elementos a una capa del IGN sumándola en el `.env`, por ejemplo `GEOSERVER_CAPAS_EDITABLES=elementos_relevados_punto,elementos_relevados_linea,elementos_relevados_poligono,localidades`, y reiniciando Django (ADR-0018). El visor fija el tipo de geometría de la capa y muestra solo sus atributos útiles. Una carga completa con `cargar_capas_ign.py` recrea las tablas del IGN y borra lo agregado; `--solo-publicar` no lo toca.

### Ver solo el mapa

En pantallas anchas, el botón **Ocultar capas** (arriba del panel de capas) o la tecla **L** esconden el panel y el mapa ocupa todo el ancho. **Mostrar capas**, arriba a la izquierda del mapa, lo vuelve a abrir. El navegador recuerda la elección. Para ganar más lugar, también se puede plegar el menú lateral de la administración.

### Atajos de teclado

En el visor, **?** muestra la lista de atajos: una tecla por herramienta (V, I, R, M, A), **C** para el catálogo, **L** para ocultar o mostrar el panel de capas, **G** para GeOS y **Esc** para volver a Navegar. Al dibujar o medir, **Enter** termina y **Retroceso** quita el último punto. Si el sistema pide reducir el movimiento, el mapa y el globo del inicio no se animan.

### GeOS, el asistente del visor

El botón con la mascota, en la esquina inferior derecha del mapa, abre el chat. El panel se acopla a la derecha (o abajo en pantallas angostas) sin tapar el mapa, se puede ampliar y se cierra con **Esc** (ADR-0020). Usa estas herramientas:

| Pedido de ejemplo | Herramienta |
|---|---|
| "Dejá solo la hidrografía" | `activar_capas` |
| "Llevame a Sáenz Peña" | `ir_a_lugar` |
| "¿Cuántos puentes tiene la obra de la RN 11?" | `analisis_rn11` |
| "¿Qué puentes del Chaco son de concreto?" | `consultar_elementos` |
| "¿Qué distancia hay entre Resistencia y Charata?" | `medir_distancia` |
| "¿Qué escuelas hay a menos de 5 km de la RN 16?" | `elementos_a_distancia` |
| "¿Cuál es el destacamento policial más cercano a Villa Ángela?" | `mas_cercano` |
| "¿Qué cursos de agua cruzan la RN 11?" | `cruces_con_ruta` |
| "¿Cuántos km tiene la RN 16 en el Chaco?" | `largo_en_chaco` |
| "Cargá una obra en Fontana llamada Obrador" | `preparar_elemento` (en cualquier capa habilitada) |

Los análisis espaciales usan POSGAR 2007 faja 5 y quedan resaltados en el mapa (**Quitar resaltado** los borra). Las mediciones entre localidades son en línea recta y se borran desde **Medir distancia**. GeOS no guarda datos: deja el formulario de **Agregar elemento** completo y la persona aprieta **Guardar elemento**.

Para habilitarlo, cargá `DEEPSEEK_API_KEY` en `.env` (se obtiene en [platform.deepseek.com](https://platform.deepseek.com)) y reiniciá la aplicación. Los mensajes y los datos consultados se envían a DeepSeek, que es un servicio pago (ADR-0019). Las herramientas están en `apps/asistente/herramientas/`.

### Capas IGN y bases de datos

El servicio `db` guarda las cuentas y sesiones de Django en PostgreSQL. `postgis` (base `sig_ign`, puerto 5433) guarda las 47 capas del IGN y las tres capas de relevamiento propio. GeoServer accede a `postgis` por la red de Compose y publica las capas en el espacio `ign` (ADR-0015).

Para preparar una instalación nueva se necesita el ZIP del SIG IGN 250 en `docs/tpi/sig_ign.zip` y Docker; no hace falta instalar GDAL. Con `postgis` y `geoserver` en marcha:

```powershell
.venv\Scripts\python scripts\cargar_capas_ign.py                  # carga, publica y aplica estilos
.venv\Scripts\python scripts\cargar_capas_ign.py --solo-publicar  # solo publicación y estilos
```

El script carga los shapefiles con `ogr2ogr` de la imagen oficial de GDAL, crea la capa editable, publica todo en GeoServer y aplica la simbología por clases de `scripts/simbologia_ign.py` (ADR-0014), que es la que muestra la leyenda del visor. Se puede repetir: recrea las tablas y actualiza los estilos. Las 47 capas suman 570.443 elementos.

Para actualizar la cartografía de **capas ya publicadas**, elegí el espacio que usa el visor y corré solo los estilos. En PowerShell, para una instalación con el espacio `ign_cargado`:

```powershell
$env:GEOSERVER_WORKSPACE = "ign_cargado"
python scripts/cargar_capas_ign.py --solo-estilos
# Si publicaste también los cuatro resultados de la RN 11:
python scripts/publicar_analisis_rn11.py --solo-estilos
```

Este modo actualiza los SLD en GeoServer y conserva las tablas y los relevamientos. Usá `ign` si ese es tu espacio. Al recargar el visor, cada capa desplegada muestra las clases de su estilo WMS como texto y muestras vectoriales. Las clases con escala mínima de visualización indican cuánto hay que acercarse.

Si tenés el volumen `datos_gis` de la versión anterior (servicio `gisdb`), ya no se usa: corré el script para cargar `postgis` y borralo con `docker volume rm <proyecto>_datos_gis`.

El [inventario de capas y cambios](docs/bitacora/secciones/09-inventario-capas-ign.md) detalla los nombres, geometrías, cantidades, verificaciones y pendientes para el equipo.

## Configurar el acceso con Google

El proyecto usa Django allauth con Google como único proveedor. La consigna del TPI no exige este login; es la forma de acceso elegida para Administración y el visor. No hace falta crear una cuenta de Google nueva ni obtener una clave de Google Maps: el fondo del mapa usa Argenmap del IGN.

Si el equipo ya tiene un cliente OAuth, se pueden reutilizar sus credenciales siempre que incluya la URI local. Si todavía no existe:

1. Entrar con la cuenta habitual a [Google Auth Platform](https://console.cloud.google.com/auth/overview) y seleccionar o crear un proyecto.
2. Configurar la aplicación y su información de contacto. Para cuentas personales, elegir público externo; si se mantiene en pruebas, agregar las cuentas que correspondan como usuarios de prueba.
3. En **Clientes → Crear cliente**, elegir **Aplicación web**. El callback lo recibe Django, aunque se ejecute en la computadora local.
4. En **URI de redirección autorizados**, agregar exactamente `http://localhost:8000/accounts/google/login/callback/`. Para entrar también por `127.0.0.1`, agregar por separado `http://127.0.0.1:8000/accounts/google/login/callback/`.
5. Descargar el JSON del cliente y guardarlo fuera del repositorio. Copiar `web.client_id` a `GOOGLE_CLIENT_ID` y `web.client_secret` a `GOOGLE_CLIENT_SECRET` en `.env`.
6. Reiniciar Django y entrar a http://localhost:8000/administracion/visor/.

El secreto pertenece a la aplicación; no es la contraseña personal de Google. La configuración actual pide perfil y correo. No necesita orígenes JavaScript para este flujo de autenticación del servidor. Referencia: [documentación de clientes OAuth de Google](https://support.google.com/cloud/answer/15549257?hl=es).

La revisión de cumplimiento de la consigna está en [docs/revision-2026-11-12.md](docs/revision-2026-11-12.md).

## Estructura

- `config/`, `apps/`, `templates/`: proyecto Django.
- `frontend/`: React + Vite + shadcn (Base UI) y coss.
- `docker-compose.yml`: PostgreSQL, PostGIS y GeoServer locales; Django corre con `runserver`. `.github/workflows/`: comprobaciones de calidad y pruebas.
- `docs/bitacora/`: fuentes de la bitácora; `python scripts/generar_bitacora.py` genera el Markdown y el PDF.
- `docs/qgis-mcp-y-skill.md`: configuración de QGIS MCP para el análisis y la cartografía.
- `AGENTS.md` y `.agents/skills/`: instrucciones para trabajar en el repositorio.

## Pruebas de navegador y capturas

- `pnpm --dir e2e probar`: pruebas Playwright con servidor y base propios (ver [e2e/README.md](e2e/README.md)).
- `pnpm --dir e2e capturas`: capturas de pantalla reales en `docs/capturas/`.

## Calidad

```powershell
.venv\Scripts\ruff check .
.venv\Scripts\python manage.py test --settings=config.settings.test
pnpm --dir frontend typecheck
```

CI (`0-calidad`) corre lo mismo contra PostgreSQL, compila el frontend y verifica la bitácora.
