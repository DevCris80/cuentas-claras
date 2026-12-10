import * as DropdownMenuPrimitive from '@radix-ui/react-dropdown-menu'
import { Check, ChevronDown } from 'lucide-react'
import { createElement, type CSSProperties, type ReactNode } from 'react'

import { Button } from './ui/button'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuRadioGroup,
  DropdownMenuTrigger,
} from './ui/dropdown-menu'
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

/** Desplegable con una cuadrícula de círculos pequeños: cerrado ocupa una sola línea. */
function SelectorEnCuadricula(props: {
  etiqueta: string
  valor: string
  elegido: string
  muestra: ReactNode
  onCambiar: (valor: string) => void
  children: ReactNode
}) {
  return (
    <DropdownMenu>
      <DropdownMenuTrigger asChild>
        <Button
          variant="secondary"
          type="button"
          className="w-full min-w-0 justify-start"
          aria-label={`${props.etiqueta}: ${props.elegido}`}
        >
          {props.muestra}
          <span className="min-w-0 flex-1 truncate text-left">{props.elegido}</span>
          <ChevronDown aria-hidden="true" />
        </Button>
      </DropdownMenuTrigger>
      <DropdownMenuContent align="start" aria-label={props.etiqueta}>
        <DropdownMenuRadioGroup
          value={props.valor}
          onValueChange={props.onCambiar}
          className="grid grid-cols-6 gap-1 p-1"
        >
          {props.children}
        </DropdownMenuRadioGroup>
      </DropdownMenuContent>
    </DropdownMenu>
  )
}

const ESTILO_DE_CIRCULO =
  'flex size-8 cursor-pointer items-center justify-center rounded-full outline-none focus:bg-hover focus:ring-2 focus:ring-acento/40'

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
    <SelectorEnCuadricula
      etiqueta={etiqueta}
      valor={valor}
      elegido={COLORES.find((c) => c.valor === valor)?.nombre ?? valor}
      muestra={<PuntoDeColor color={valor} className="size-4" />}
      onCambiar={(nuevo) => onCambiar(nuevo as Color)}
    >
      {COLORES.map((color) => (
        <DropdownMenuPrimitive.RadioItem
          key={color.valor}
          value={color.valor}
          textValue={color.nombre}
          aria-label={color.nombre}
          title={color.nombre}
          className={ESTILO_DE_CIRCULO}
        >
          <span
            className="flex size-5 items-center justify-center rounded-full text-tarjeta"
            style={{ backgroundColor: tonoDe(color.valor) }}
          >
            {valor === color.valor && <Check className="size-3" strokeWidth={3} />}
          </span>
        </DropdownMenuPrimitive.RadioItem>
      ))}
    </SelectorEnCuadricula>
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
  return (
    <SelectorEnCuadricula
      etiqueta="Ícono"
      valor={valor}
      elegido={ICONOS.find((i) => i.valor === valor)?.nombre ?? valor}
      muestra={<IconoDeCategoria color={color} icono={valor} className="size-7" />}
      onCambiar={(nuevo) => onCambiar(nuevo as Icono)}
    >
      {ICONOS.map(({ valor: icono, nombre, Dibujo }) => (
        <DropdownMenuPrimitive.RadioItem
          key={icono}
          value={icono}
          textValue={nombre}
          aria-label={nombre}
          title={nombre}
          // `inset-ring` y no un `boxShadow` en línea: este taparía el aro de foco.
          className={cn(
            ESTILO_DE_CIRCULO,
            valor === icono ? 'inset-ring-2 inset-ring-current' : 'text-secundario',
          )}
          style={valor === icono ? fondoDe(color) : undefined}
        >
          <Dibujo className="size-4" />
        </DropdownMenuPrimitive.RadioItem>
      ))}
    </SelectorEnCuadricula>
  )
}
