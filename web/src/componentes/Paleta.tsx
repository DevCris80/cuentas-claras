import { Check } from 'lucide-react'
import { createElement, type CSSProperties } from 'react'

import { ToggleGroup, ToggleGroupItem } from './ui/toggle-group'
import { type Color, COLORES, dibujoDe, type Icono, ICONOS, tonoDe } from '@/lib/paleta'
import { cn } from '@/lib/utilidades'

/** Fondo del tono al 16 %, para que el ícono encima se lea en claro y en oscuro. */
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
  return (
    <span
      aria-hidden="true"
      className={cn('inline-flex size-9 shrink-0 items-center justify-center rounded-full', className)}
      style={fondoDe(color)}
    >
      {createElement(dibujoDe(icono), { className: 'size-[1.125rem]', strokeWidth: 2 })}
    </span>
  )
}

/**
 * El ícono de una `Categoría` en pequeño, para dentro de una opción, con la misma píldora
 * al 16 %. Seleccionada, toma el color del texto de selección: un tono claro sobre el
 * malva no se leería en oscuro.
 */
export function IconoSuelto({ color, icono }: { color: Color; icono: Icono }) {
  return (
    <span
      aria-hidden="true"
      className="inline-flex size-7 shrink-0 items-center justify-center rounded-full text-(--tono) in-data-[state=on]:text-current"
      style={
        {
          '--tono': tonoDe(color),
          backgroundColor: `color-mix(in srgb, ${tonoDe(color)} 16%, transparent)`,
        } as CSSProperties
      }
    >
      {createElement(dibujoDe(icono), { className: 'size-4' })}
    </span>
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

/**
 * El nombre de una `Cuenta` con su punto de color delante. Un nombre largo baja de línea
 * en vez de salirse o tapar lo que tiene al lado (en un selector cerrado, se corta).
 */
export function NombreDeCuenta({
  cuenta,
  className,
  punto,
}: {
  cuenta: { nombre: string; color: Color }
  className?: string
  punto?: string
}) {
  return (
    <span className={cn('inline-flex max-w-full min-w-0 items-center gap-1.5', className)}>
      <PuntoDeColor color={cuenta.color} className={punto} />
      {/* En el botón de un selector va en una sola línea, cortada si no cabe. */}
      <span className="min-w-0 break-words in-data-[slot=select-trigger]:truncate">
        {cuenta.nombre}
      </span>
    </span>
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

/**
 * Elige el ícono de una `Categoría`. El elegido se ve ya como quedará: con el color
 * elegido, sobre su píldora al 16 % y con un aro del mismo tono.
 */
export function SelectorDeIcono({
  valor,
  color,
  onCambiar,
}: {
  valor: Icono
  color: Color
  onCambiar: (icono: Icono) => void
}) {
  // El aro va con `inset-ring` y no con un `boxShadow` en línea: este taparía el aro de
  // foco, que también es una sombra.
  const elegido = {
    '--tono': tonoDe(color),
    color: tonoDe(color),
    backgroundColor: `color-mix(in srgb, ${tonoDe(color)} 16%, var(--tarjeta))`,
  } as CSSProperties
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
          className={cn(
            'aspect-square h-auto p-0',
            valor === icono && 'inset-ring-2 inset-ring-(--tono)',
          )}
          style={valor === icono ? elegido : undefined}
        >
          <Dibujo className="size-5" />
        </ToggleGroupItem>
      ))}
    </ToggleGroup>
  )
}
