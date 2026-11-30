import mascota from "@/assets/asistente-mascota.png"
import { cn } from "@/lib/utils"

// Logo del asistente. Es decorativo: el nombre accesible lo pone el control que la contiene.
export function Mascota({ className }: { className?: string }) {
  return <img src={mascota} alt="" draggable={false} className={cn("pointer-events-none shrink-0 object-contain select-none", className)} />
}
