import { useEffect, useState } from "react"
import type { Geometry } from "ol/geom"
import { Check, CircleAlert, Lock, MapPin, MapPinPlus, Pentagon, Spline, Undo2 } from "lucide-react"
import { toast } from "sonner"
import { Alert, AlertDescription } from "@/components/ui/alert"
import { Button } from "@/components/ui/button"
import { Field, FieldError, FieldGroup, FieldLabel } from "@/components/ui/field"
import { Input } from "@/components/ui/input"
import { NativeSelect, NativeSelectOption } from "@/components/ui/native-select"
import { Spinner } from "@/components/ui/spinner"
import { Textarea } from "@/components/ui/textarea"
import { ToggleGroup, ToggleGroupItem } from "@/components/ui/toggle-group"
import type { TrazoEnCurso } from "../herramientas/use-dibujo"
import { CAPAS_RELEVAMIENTO, GRUPO_RELEVAMIENTO } from "../catalogo"
import { deshacerAlta, describirCapa, insertarElemento } from "../ogc"
import type { CampoCapa, CapaWms, EsquemaCapa, TipoGeometria } from "../types"
import { ConfirmarAlta } from "./confirmar-alta"
import { PanelFlotante } from "./panel-flotante"

const GEOMETRIAS: { id: TipoGeometria; etiqueta: string; icono: typeof MapPin; ayuda: string }[] = [
  { id: "Point", etiqueta: "Punto", icono: MapPin, ayuda: "Hacé clic donde va el punto." },
  { id: "LineString", etiqueta: "Línea", icono: Spline, ayuda: "Clic en cada vértice. Terminá con el botón, Enter o doble clic." },
  { id: "Polygon", etiqueta: "Polígono", icono: Pentagon, ayuda: "Clic en cada vértice. Cerrá con el botón, Enter o doble clic." },
]

const hoy = () => new Date().toISOString().slice(0, 10)

// Tipo de geometría de una capa del relevamiento propio; undefined si es de otra capa.
const tipoPropio = (capa: string) =>
  (Object.keys(CAPAS_RELEVAMIENTO) as TipoGeometria[]).find((tipo) => CAPAS_RELEVAMIENTO[tipo] === capa)

function Campo({ campo, valor, error, onCambiar }: {
  campo: CampoCapa
  valor: string
  error?: string
  onCambiar: (valor: string) => void
}) {
  const id = `campo-${campo.nombre}`
  const comunes = {
    id,
    name: campo.nombre,
    value: valor,
    "aria-invalid": Boolean(error),
    "aria-describedby": error ? `${id}-error` : undefined,
  }
  const largo = campo.tipo === "texto" && /descrip|observ|coment/.test(campo.nombre)
  const tipoInput = { fecha: "date", entero: "number", numero: "number", booleano: "text", texto: "text" }[campo.tipo]
  return (
    <Field data-invalid={Boolean(error)}>
      <FieldLabel htmlFor={id}>
        {campo.etiqueta}
        {campo.obligatorio && <span aria-hidden="true">*</span>}
      </FieldLabel>
      {campo.opciones ? (
        <NativeSelect {...comunes} onChange={(evento) => onCambiar(evento.target.value)}>
          <NativeSelectOption value="">Elegí una opción</NativeSelectOption>
          {campo.opciones.map((opcion) => (
            <NativeSelectOption key={opcion} value={opcion}>
              {opcion}
            </NativeSelectOption>
          ))}
        </NativeSelect>
      ) : largo ? (
        <Textarea {...comunes} rows={3} onChange={(evento) => onCambiar(evento.target.value)} />
      ) : (
        <Input
          {...comunes}
          type={tipoInput}
          step={campo.tipo === "entero" ? 1 : campo.tipo === "numero" ? "any" : undefined}
          onChange={(evento) => onCambiar(evento.target.value)}
        />
      )}
      {error && <FieldError id={`${id}-error`}>{error}</FieldError>}
    </Field>
  )
}

// Mientras se marca una línea o un polígono: cuántos puntos van y cómo terminarlo o deshacer el último.
function ControlesDeTrazo({ trazo }: { trazo: TrazoEnCurso }) {
  const alcanza = trazo.vertices >= trazo.minimo
  return (
    <div className="flex flex-col gap-2 rounded-lg border bg-muted/40 p-3">
      <p className="text-sm" aria-live="polite">
        {trazo.vertices} {trazo.vertices === 1 ? "punto marcado" : "puntos marcados"}
        {!alcanza && <span className="text-muted-foreground"> · faltan {trazo.minimo - trazo.vertices} para poder terminar</span>}
      </p>
      <div className="flex gap-2">
        <Button type="button" variant="outline" size="sm" className="flex-1" onClick={trazo.quitarUltimo}>
          <Undo2 /> Quitar último punto
        </Button>
        <Button type="button" size="sm" className="flex-1" disabled={!alcanza} onClick={trazo.terminar}>
          <Check /> Terminar
        </Button>
      </div>
    </div>
  )
}

type Props = {
  capas: CapaWms[]
  capa: string
  onCapa: (capa: string) => void
  tipo: TipoGeometria
  onTipo: (tipo: TipoGeometria) => void
  geometria: Geometry | null
  // Línea o polígono a medio marcar; null si no hay trazo en curso.
  trazo: TrazoEnCurso | null
  onDescartar: () => void
  onGuardado: (capa: string) => void
  // Después de deshacer un alta: la capa se vuelve a dibujar sin el elemento.
  onDeshecho: (capa: string) => void
  deshacerUrl: string
  wfsUrl: string
  transaccionUrl: string
  csrf: string
  // Valores con los que arranca el formulario (los propone el asistente).
  valoresIniciales?: Record<string, string>
}

// Carga de un elemento nuevo en 3 pasos: capa y tipo de geometría → dibujo → atributos.
// Los campos salen del DescribeFeatureType de la capa; se guarda por WFS-T. En el relevamiento
// propio la geometría elige la capa (una por tipo, ADR-0022), y mientras haya un elemento en curso
// no se puede cambiar de geometría ni de capa: primero se guarda o se descarta.
export function PanelAgregar(props: Props) {
  const { capas, capa, onCapa, tipo, onTipo, geometria, trazo, onDescartar, onGuardado, valoresIniciales } = props
  const [esquema, setEsquema] = useState<EsquemaCapa | null>(null)
  const [errorEsquema, setErrorEsquema] = useState<string | null>(null)
  const [valores, setValores] = useState<Record<string, string>>({})
  const [errores, setErrores] = useState<Record<string, string>>({})
  const [guardando, setGuardando] = useState(false)
  const [confirmando, setConfirmando] = useState(false)

  useEffect(() => {
    if (!capa) return
    const control = new AbortController()
    setEsquema(null)
    setErrorEsquema(null)
    describirCapa(props.wfsUrl, capa, control.signal)
      .then((resultado) => {
        setEsquema(resultado)
        const fechas = resultado.campos.filter((c) => c.tipo === "fecha").map((c) => [c.nombre, hoy()])
        setValores({ ...Object.fromEntries(fechas), ...valoresIniciales })
      })
      .catch(() => !control.signal.aborted && setErrorEsquema("No se pudieron leer los campos de la capa."))
    return () => control.abort()
  }, [capa, props.wfsUrl, valoresIniciales])

  // Las capas del IGN admiten un solo tipo de geometría (localidades: punto); se fija al elegirla.
  const tipoFijo = esquema?.capa === capa ? esquema.geometria.tipo : null
  useEffect(() => {
    if (tipoFijo && tipoFijo !== tipo) onTipo(tipoFijo)
  }, [tipoFijo, tipo, onTipo])

  if (capas.length === 0) {
    return (
      <PanelFlotante icono={<MapPinPlus />} titulo="Agregar elemento">
        <p className="p-4 text-sm text-muted-foreground">No hay capas editables publicadas en GeoServer.</p>
      </PanelFlotante>
    )
  }

  const capaElegida = capas.find((c) => c.nombre === capa)
  const titulo = capaElegida?.titulo ?? capa
  // Las capas del IGN son datos oficiales: se pide confirmación antes de agregarles algo.
  const esOficial = capaElegida ? capaElegida.grupo !== GRUPO_RELEVAMIENTO : false
  const enCurso = Boolean(geometria || trazo)
  const propia = Boolean(tipoPropio(capa))
  const disponible = (id: TipoGeometria) =>
    propia ? capas.some((c) => c.nombre === CAPAS_RELEVAMIENTO[id]) : !tipoFijo || id === tipoFijo
  const elegirTipo = (id: TipoGeometria) => {
    if (propia) onCapa(CAPAS_RELEVAMIENTO[id])
    onTipo(id)
  }
  const elegirCapa = (nombre: string) => {
    onCapa(nombre)
    const tipoDeLaCapa = tipoPropio(nombre)
    if (tipoDeLaCapa) onTipo(tipoDeLaCapa)
  }

  const deshacer = async (id: string, nombre: string) => {
    try {
      await deshacerAlta(props.deshacerUrl, props.csrf, id)
      props.onDeshecho(capa)
      toast.success(`Se quitó «${nombre}» de ${titulo}.`)
    } catch (error) {
      toast.error(error instanceof Error ? error.message : "No se pudo deshacer.")
    }
  }

  const guardar = async (confirmado = false) => {
    if (!esquema || !geometria) return
    const faltan = Object.fromEntries(
      esquema.campos.filter((c) => c.obligatorio && !valores[c.nombre]?.trim()).map((c) => [c.nombre, "Completá este campo."]),
    )
    setErrores(faltan)
    if (Object.keys(faltan).length > 0) return
    if (esOficial && !confirmado) return setConfirmando(true)
    setConfirmando(false)
    setGuardando(true)
    try {
      const id = await insertarElemento(props.transaccionUrl, props.csrf, esquema, geometria, valores)
      const nombre = valores.nombre?.trim() || "el elemento"
      toast.success(`Elemento guardado en ${titulo}.`, {
        duration: 10_000,
        action: id ? { label: "Deshacer", onClick: () => void deshacer(id, nombre) } : undefined,
      })
      setValores(Object.fromEntries(esquema.campos.filter((c) => c.tipo === "fecha").map((c) => [c.nombre, hoy()])))
      onGuardado(capa)
    } catch (error) {
      toast.error(error instanceof Error ? error.message : "No se pudo guardar el elemento.")
    } finally {
      setGuardando(false)
    }
  }

  const ayuda = GEOMETRIAS.find((g) => g.id === tipo)?.ayuda
  return (
    <PanelFlotante
      icono={<MapPinPlus />}
      titulo="Agregar elemento"
      descripcion={geometria ? "Podés mover los vértices antes de guardar." : ayuda}
      acciones={
        geometria && (
          <>
            <Button variant="outline" size="sm" onClick={onDescartar} disabled={guardando}>
              Descartar
            </Button>
            <Button size="sm" onClick={() => guardar()} disabled={guardando || !esquema}>
              {guardando ? "Guardando…" : "Guardar elemento"}
            </Button>
          </>
        )
      }
    >
      <ConfirmarAlta
        abierto={confirmando}
        nombre={valores.nombre?.trim() ?? ""}
        capa={titulo}
        onCancelar={() => setConfirmando(false)}
        onConfirmar={() => guardar(true)}
      />
      <form className="flex flex-col gap-4 p-3" noValidate onSubmit={(evento) => (evento.preventDefault(), guardar())}>
        <FieldGroup className="gap-3">
          {capas.length > 1 && (
            <Field>
              <FieldLabel htmlFor="capa-editable">Capa</FieldLabel>
              <NativeSelect
                id="capa-editable"
                value={capa}
                disabled={enCurso}
                onChange={(evento) => elegirCapa(evento.target.value)}
              >
                {capas.map((c) => (
                  <NativeSelectOption key={c.nombre} value={c.nombre}>
                    {c.titulo}
                  </NativeSelectOption>
                ))}
              </NativeSelect>
            </Field>
          )}
          <Field>
            <FieldLabel>Geometría</FieldLabel>
            <ToggleGroup
              variant="outline"
              spacing={0}
              className="w-full"
              value={[tipo]}
              onValueChange={(valor) => valor[0] && elegirTipo(valor[0] as TipoGeometria)}
            >
              {GEOMETRIAS.map(({ id, etiqueta: texto, icono: Icono }) => (
                <ToggleGroupItem
                  key={id}
                  value={id}
                  className="flex-1"
                  size="sm"
                  disabled={id !== tipo && (enCurso || !disponible(id))}
                >
                  <Icono /> {texto}
                </ToggleGroupItem>
              ))}
            </ToggleGroup>
            {enCurso ? (
              <p className="flex items-start gap-1.5 text-xs text-muted-foreground">
                <Lock aria-hidden className="mt-0.5 size-3 shrink-0" />
                Terminá este elemento (guardalo o descartalo) para relevar otro tipo de geometría.
              </p>
            ) : propia ? (
              <p className="text-xs text-muted-foreground">Cada tipo de geometría se guarda en su propia capa.</p>
            ) : (
              tipoFijo && (
                <p className="text-xs text-muted-foreground">
                  Esta capa solo admite elementos de tipo {GEOMETRIAS.find((g) => g.id === tipoFijo)?.etiqueta.toLowerCase()}.
                </p>
              )
            )}
          </Field>
        </FieldGroup>
        {trazo && <ControlesDeTrazo trazo={trazo} />}
        {!geometria && !trazo && (
          <div className="rounded-lg border border-dashed px-3 py-4 text-center text-sm text-muted-foreground">
            Dibujá el elemento en el mapa para cargar sus datos.
          </div>
        )}
        {geometria && errorEsquema && (
          <Alert variant="destructive">
            <CircleAlert />
            <AlertDescription>{errorEsquema}</AlertDescription>
          </Alert>
        )}
        {geometria && !esquema && !errorEsquema && (
          <div className="flex items-center gap-2 text-sm text-muted-foreground">
            <Spinner /> Leyendo campos…
          </div>
        )}
        {geometria && esquema && (
          <FieldGroup className="gap-3">
            {esquema.campos.map((campo) => (
              <Campo
                key={campo.nombre}
                campo={campo}
                valor={valores[campo.nombre] ?? ""}
                error={errores[campo.nombre]}
                onCambiar={(valor) => setValores((actuales) => ({ ...actuales, [campo.nombre]: valor }))}
              />
            ))}
          </FieldGroup>
        )}
        <button type="submit" hidden />
      </form>
    </PanelFlotante>
  )
}
