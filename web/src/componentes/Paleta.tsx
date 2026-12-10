import * as DropdownMenuPrimitive from '@radix-ui/react-dropdown-menu'
import { Check, ChevronDown, Plus } from 'lucide-react'
import { createElement, type CSSProperties, type ReactNode, useRef } from 'react'

import { Button } from './ui/button'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuRadioGroup,
  DropdownMenuTrigger,
} from './ui/dropdown-menu'
import { useCategorias, useCuentas } from '@/lib/consultas'
import {
  type Color,
  COLORES,
  dibujoDe,
  type Icono,
  ICONOS_DE,
  nombreDeIcono,
  tonoDe,
} from '@/lib/paleta'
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

/** Desplegable con las opciones en cuadrícula: cerrado ocupa una sola línea. */
function SelectorEnCuadricula(props: {
  etiqueta: string
  valor: string
  elegido: string
  boton: ReactNode
  columnas: string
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
          {props.boton}
          <ChevronDown aria-hidden="true" className="ml-auto" />
        </Button>
      </DropdownMenuTrigger>
      <DropdownMenuContent
        align="start"
        aria-label={props.etiqueta}
        className="max-h-(--radix-dropdown-menu-content-available-height) overflow-y-auto"
      >
        <DropdownMenuRadioGroup
          value={props.valor}
          onValueChange={props.onCambiar}
          className={cn('grid gap-1 p-1', props.columnas)}
        >
          {props.children}
        </DropdownMenuRadioGroup>
      </DropdownMenuContent>
    </DropdownMenu>
  )
}

const ESTILO_DE_OPCION =
  'flex cursor-pointer items-center rounded-full outline-none focus:bg-hover focus:ring-2 focus:ring-acento/40'

/**
 * Elige un color: los de la paleta, los propios que ya use alguna `Categoría` o `Cuenta`,
 * o uno nuevo con «+». En pantalla solo se ve el color; el nombre queda para lectores.
 */
export function SelectorDeColor({
  valor,
  onCambiar,
  etiqueta = 'Color',
}: {
  valor: Color
  onCambiar: (color: Color) => void
  etiqueta?: string
}) {
  const categorias = useCategorias()
  const cuentas = useCuentas()
  const selectorDelSistema = useRef<HTMLInputElement>(null)
  const usados = [...(categorias.data ?? []), ...(cuentas.data ?? [])].map((x) => x.color)
  const propios = [...new Set([...usados, valor])].filter((c) => c.startsWith('#'))
  const opciones = [
    ...COLORES,
    ...propios.map((c) => ({ valor: c, nombre: `Color propio ${c}` })),
  ]

  return (
    <>
      <SelectorEnCuadricula
        etiqueta={etiqueta}
        valor={valor}
        elegido={opciones.find((c) => c.valor === valor)?.nombre ?? valor}
        boton={<PuntoDeColor color={valor} className="size-5" />}
        columnas="grid-cols-6"
        onCambiar={onCambiar}
      >
        {opciones.map((color) => (
          <DropdownMenuPrimitive.RadioItem
            key={color.valor}
            value={color.valor}
            aria-label={color.nombre}
            className={cn(ESTILO_DE_OPCION, 'size-8 justify-center')}
          >
            <span
              className="flex size-5 items-center justify-center rounded-full text-tarjeta"
              style={{ backgroundColor: tonoDe(color.valor) }}
            >
              {valor === color.valor && <Check className="size-3" strokeWidth={3} />}
            </span>
          </DropdownMenuPrimitive.RadioItem>
        ))}
        <DropdownMenuPrimitive.Item
          aria-label="Agregar un color"
          className={cn(ESTILO_DE_OPCION, 'size-8 justify-center text-secundario')}
          onSelect={() => {
            const campo = selectorDelSistema.current
            if (!campo) return
            // El selector abre en el color actual; uno de la paleta se lee de su variable.
            campo.value = valor.startsWith('#')
              ? valor
              : getComputedStyle(campo).getPropertyValue(`--paleta-${valor}`).trim()
            campo.click()
          }}
        >
          <Plus className="size-5" />
        </DropdownMenuPrimitive.Item>
      </SelectorEnCuadricula>
      {/* Fuera del menú: al elegir «+» el menú se cierra y el campo tiene que seguir ahí. */}
      <input
        ref={selectorDelSistema}
        type="color"
        className="sr-only"
        tabIndex={-1}
        aria-hidden="true"
        onChange={(e) => onCambiar(e.target.value)}
      />
    </>
  )
}

/** Elige el ícono de una `Categoría` entre los de su tipo, cada uno con su nombre al lado. */
export function SelectorDeIcono({
  valor,
  tipo,
  color,
  onCambiar,
}: {
  valor: Icono
  tipo: keyof typeof ICONOS_DE
  color: Color
  onCambiar: (icono: Icono) => void
}) {
  // Una categoría anterior puede tener un ícono del otro tipo: sigue apareciendo.
  const opciones = ICONOS_DE[tipo].includes(valor) ? ICONOS_DE[tipo] : [valor, ...ICONOS_DE[tipo]]
  return (
    <SelectorEnCuadricula
      etiqueta="Ícono"
      valor={valor}
      elegido={nombreDeIcono(valor)}
      boton={
        <>
          <IconoDeCategoria color={color} icono={valor} className="size-7" />
          <span className="min-w-0 truncate">{nombreDeIcono(valor)}</span>
        </>
      }
      columnas="grid-cols-2"
      onCambiar={(nuevo) => onCambiar(nuevo as Icono)}
    >
      {opciones.map((icono) => (
        <DropdownMenuPrimitive.RadioItem
          key={icono}
          value={icono}
          textValue={nombreDeIcono(icono)}
          // `inset-ring` y no un `boxShadow` en línea: este taparía el aro de foco.
          className={cn(
            ESTILO_DE_OPCION,
            'gap-2 py-1.5 pr-3 pl-2 text-sm',
            valor === icono && 'inset-ring-2 inset-ring-current',
          )}
          style={valor === icono ? fondoDe(color) : undefined}
        >
          {createElement(dibujoDe(icono), { className: 'size-4 shrink-0' })}
          {nombreDeIcono(icono)}
        </DropdownMenuPrimitive.RadioItem>
      ))}
    </SelectorEnCuadricula>
  )
}
