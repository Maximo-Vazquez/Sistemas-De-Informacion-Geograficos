import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from "@/components/ui/alert-dialog"

// Antes de agregar un elemento a una capa oficial del IGN: qué se va a agregar, dónde y cómo deshacerlo.
export function ConfirmarAlta({
  abierto,
  nombre,
  capa,
  onCancelar,
  onConfirmar,
}: {
  abierto: boolean
  nombre: string
  capa: string
  onCancelar: () => void
  onConfirmar: () => void
}) {
  return (
    <AlertDialog open={abierto} onOpenChange={(valor) => !valor && onCancelar()}>
      <AlertDialogContent>
        <AlertDialogHeader>
          <AlertDialogTitle>
            ¿Agregar «{nombre || "el elemento"}» a {capa}?
          </AlertDialogTitle>
          <AlertDialogDescription>
            {capa} es una capa oficial del IGN. Después de guardar vas a poder deshacerlo desde el aviso, durante unos
            segundos.
          </AlertDialogDescription>
        </AlertDialogHeader>
        <AlertDialogFooter>
          <AlertDialogCancel>Cancelar</AlertDialogCancel>
          <AlertDialogAction onClick={onConfirmar}>Agregar a {capa}</AlertDialogAction>
        </AlertDialogFooter>
      </AlertDialogContent>
    </AlertDialog>
  )
}
