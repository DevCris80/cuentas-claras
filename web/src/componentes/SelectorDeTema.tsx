import { Monitor, Moon, Sun } from 'lucide-react'

import { useTema, type Tema } from '@/lib/tema'
import { Button } from './ui/button'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuRadioGroup,
  DropdownMenuRadioItem,
  DropdownMenuTrigger,
} from './ui/dropdown-menu'

const OPCIONES: { valor: Tema; nombre: string; Icono: typeof Sun }[] = [
  { valor: 'claro', nombre: 'Claro', Icono: Sun },
  { valor: 'oscuro', nombre: 'Oscuro', Icono: Moon },
  { valor: 'sistema', nombre: 'Sistema', Icono: Monitor },
]

/** Interruptor manual del tema. La elección se recuerda en el dispositivo. */
export function SelectorDeTema() {
  const { tema, cambiarTema } = useTema()
  const actual = OPCIONES.find((opcion) => opcion.valor === tema) ?? OPCIONES[2]
  const Icono = actual.Icono

  return (
    <DropdownMenu>
      <DropdownMenuTrigger asChild>
        <Button
          variant="ghost"
          size="icon"
          aria-label={`Tema: ${actual.nombre}. Cambiar tema`}
          title={`Tema: ${actual.nombre}`}
        >
          <Icono />
        </Button>
      </DropdownMenuTrigger>
      <DropdownMenuContent align="end">
        <DropdownMenuRadioGroup
          value={tema}
          onValueChange={(valor) => cambiarTema(valor as Tema)}
        >
          {OPCIONES.map((opcion) => (
            <DropdownMenuRadioItem key={opcion.valor} value={opcion.valor}>
              <opcion.Icono className="size-4 text-secundario" />
              {opcion.nombre}
            </DropdownMenuRadioItem>
          ))}
        </DropdownMenuRadioGroup>
      </DropdownMenuContent>
    </DropdownMenu>
  )
}
