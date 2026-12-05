import { Check, Tag } from 'lucide-react'
import type { CSSProperties } from 'react'

import { ToggleGroup, ToggleGroupItem } from './ui/toggle-group'
import { type Color, COLORES, type Icono, ICONOS, tonoDe } from '@/lib/paleta'
import { cn } from '@/lib/utilidades'

/** Fondo suave del tono, para que el ícono encima se lea en claro y en oscuro. */
function fondoDe(color: Color): CSSProperties {
  return {
    color: tonoDe(color),
    backgroundColor: `color-mix(in srgb, ${tonoDe(color)} 16%, transparent)`,
  }
}

/** El ícono de una `Categoría` sobre una píldora de su color. Decorativo: el nombre va al lado. */
export function IconoDeCategoria({
  color,
  icono,
  className,
}: {
  color: Color
  icono: Icono
  className?: string
}) {
  const Dibujo = ICONOS.find((i) => i.valor === icono)?.Dibujo ?? Tag
  return (
    <span
      aria-hidden="true"
      className={cn('inline-flex size-9 shrink-0 items-center justify-center rounded-full', className)}
      style={fondoDe(color)}
    >
      <Dibujo className="size-[1.125rem]" strokeWidth={2} />
    </span>
  )
}

/**
 * El ícono de una `Categoría` sin píldora, para dentro de una opción. Seleccionada, toma el
 * color del texto de selección: un tono claro sobre el malva no se leería en oscuro.
 */
export function IconoSuelto({ color, icono }: { color: Color; icono: Icono }) {
  const Dibujo = ICONOS.find((i) => i.valor === icono)?.Dibujo ?? Tag
  return (
    <Dibujo
      aria-hidden="true"
      className="size-4 shrink-0 text-(--tono) in-data-[state=on]:text-current"
      style={{ '--tono': tonoDe(color) } as CSSProperties}
    />
  )
}

/** Punto del color de una `Cuenta`. Decorativo: el nombre va al lado. */
export function PuntoDeColor({ color, className }: { color: Color; className?: string }) {
  return (
    <span
      aria-hidden="true"
      className={cn('inline-block size-2.5 shrink-0 rounded-full', className)}
      style={{ backgroundColor: tonoDe(color) }}
    />
  )
}

/** Elige un color de la paleta fija (no hay selector libre). */
export function SelectorDeColor({
  valor,
  onCambiar,
  etiqueta = 'Color',
}: {
  valor: Color
  onCambiar: (color: Color) => void
  etiqueta?: string
}) {
  return (
    <ToggleGroup
      type="single"
      value={valor}
      aria-label={etiqueta}
      className="grid w-full grid-cols-6 gap-1.5 p-1.5"
      onValueChange={(nuevo) => nuevo && onCambiar(nuevo as Color)}
    >
      {COLORES.map((color) => (
        <ToggleGroupItem
          key={color.valor}
          value={color.valor}
          aria-label={color.nombre}
          title={color.nombre}
          className="aspect-square h-auto p-0 data-[state=on]:bg-tarjeta"
        >
          <span
            className="flex size-7 items-center justify-center rounded-full text-tarjeta"
            style={{ backgroundColor: tonoDe(color.valor) }}
          >
            {valor === color.valor && <Check className="size-4" strokeWidth={3} />}
          </span>
        </ToggleGroupItem>
      ))}
    </ToggleGroup>
  )
}

/** Elige el ícono de una `Categoría`, mostrado ya con el color elegido. */
export function SelectorDeIcono({
  valor,
  color,
  onCambiar,
}: {
  valor: Icono
  color: Color
  onCambiar: (icono: Icono) => void
}) {
  return (
    <ToggleGroup
      type="single"
      value={valor}
      aria-label="Ícono"
      className="grid w-full grid-cols-8 gap-1 p-1.5 max-[380px]:grid-cols-4"
      onValueChange={(nuevo) => nuevo && onCambiar(nuevo as Icono)}
    >
      {ICONOS.map(({ valor: icono, nombre, Dibujo }) => (
        <ToggleGroupItem
          key={icono}
          value={icono}
          aria-label={nombre}
          title={nombre}
          className="aspect-square h-auto p-0 data-[state=on]:bg-tarjeta"
          style={valor === icono ? { color: tonoDe(color) } : undefined}
        >
          <Dibujo className="size-5" />
        </ToggleGroupItem>
      ))}
    </ToggleGroup>
  )
}
