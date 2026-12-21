import { useQueryClient } from '@tanstack/react-query'
import {
  ArrowLeftRight,
  ChartPie,
  Ellipsis,
  House,
  LogOut,
  PiggyBank,
  Plus,
  ReceiptText,
  Tags,
  WalletMinimal,
} from 'lucide-react'
import { useState } from 'react'
import { Link, Navigate, NavLink, Outlet, useLocation } from 'react-router'

import { Aparicion } from './componentes/Aparicion'
import { Marca } from './componentes/Marca'
import { MenuDeRegistro } from './componentes/MenuDeRegistro'
import { RegistroDeDeuda } from './componentes/RegistroDeDeuda'
import { RegistroDeMovimiento } from './componentes/RegistroDeMovimiento'
import { SelectorDeTema } from './componentes/SelectorDeTema'
import { Button } from './componentes/ui/button'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from './componentes/ui/dropdown-menu'
import { pantallaDe } from './lib/aparicion'
import type { ContextoDeEstructura, OpcionesDeDeuda } from './lib/estructura'
import { vigilarFoco } from './lib/foco'
import { supabase } from './lib/supabase'
import { cn } from './lib/utilidades'
import { useSesion } from './sesion'

/**
 * Secciones de la navegación. Cada pantalla nueva agrega aquí su entrada. En el celular
 * solo caben las `principal` en la barra; las demás quedan en «Más».
 */
const SECCIONES = [
  { ruta: '/', nombre: 'Inicio', Icono: House, principal: true },
  { ruta: '/movimientos', nombre: 'Movimientos', Icono: ReceiptText, principal: true },
  { ruta: '/cuentas', nombre: 'Cuentas', Icono: WalletMinimal, principal: true },
  { ruta: '/reportes', nombre: 'Reportes', Icono: ChartPie, principal: false },
  { ruta: '/planear', nombre: 'Planear', Icono: PiggyBank, principal: false },
  { ruta: '/transferencias', nombre: 'Transferir', Icono: ArrowLeftRight, principal: false },
  { ruta: '/categorias', nombre: 'Categorías', Icono: Tags, principal: false },
]

const PRINCIPALES = SECCIONES.filter((seccion) => seccion.principal)
const SECUNDARIAS = SECCIONES.filter((seccion) => !seccion.principal)

/** Marco de las pantallas privadas: exige sesión y pone la navegación. */
export function Estructura() {
  const sesion = useSesion()
  const consultas = useQueryClient()
  const { pathname, key } = useLocation()
  const [movimientoAbierto, setMovimientoAbierto] = useState(false)
  const [registroDeuda, setRegistroDeuda] = useState<OpcionesDeDeuda & { abierto: boolean }>({
    abierto: false,
  })
  // Si desde el registro se navega (p. ej. a crear una cuenta), se cierra. Se mira la
  // `key` y no la ruta: un enlace a la pantalla en la que ya se está también navega.
  const [navegacionAnterior, setNavegacionAnterior] = useState(key)
  if (navegacionAnterior !== key) {
    setNavegacionAnterior(key)
    setMovimientoAbierto(false)
    setRegistroDeuda((actual) => (actual.abierto ? { ...actual, abierto: false } : actual))
  }
  const abrirMovimiento = () => setMovimientoAbierto(true)
  const abrirDeuda = (opciones: OpcionesDeDeuda = {}) =>
    setRegistroDeuda({ ...opciones, abierto: true })

  if (sesion === undefined) return null
  if (sesion === null) return <Navigate to="/login" replace />

  async function cerrarSesion() {
    await supabase.auth.signOut()
    consultas.clear()
  }

  return (
    <div className="min-h-dvh">
      <BarraLateral
        onMovimiento={abrirMovimiento}
        onDeuda={() => abrirDeuda()}
        onCerrarSesion={cerrarSesion}
      />

      <div className="lg:pl-68">
        <div className="mx-auto flex min-h-dvh max-w-2xl flex-col lg:max-w-275 lg:px-6">
          {/* Encima de las manchas del inicio, que van en su propio contexto de apilamiento. */}
          <header className="relative z-10 flex items-center justify-between gap-3 px-4 py-4 lg:hidden">
            <Link to="/" className="flex min-w-0 items-center gap-2.5 rounded-full outline-none focus-visible:ring-2 focus-visible:ring-acento/50">
              <Marca className="size-9 shrink-0" />
              <span className="truncate text-lg font-semibold tracking-tight">Cuentas Claras</span>
            </Link>
            <div className="flex shrink-0 items-center gap-0.5">
              <SelectorDeTema />
              <Button variant="ghost" size="sm" onClick={cerrarSesion}>
                Cerrar sesión
              </Button>
            </div>
          </header>

          {/* Abajo deja libre el alto de la barra flotante más el área segura de iOS. Recibe
              el foco cuando desaparece lo que lo tenía (`lib/foco.ts`). */}
          <main
            ref={vigilarFoco}
            tabIndex={-1}
            className="flex-1 px-4 outline-none pb-[calc(env(safe-area-inset-bottom)+7rem)] lg:pt-8 lg:pb-12">
            <Aparicion key={pantallaDe(pathname)} pantalla={pantallaDe(pathname)}>
              <Outlet
                context={{ abrirMovimiento, abrirDeuda } satisfies ContextoDeEstructura}
              />
            </Aparicion>
          </main>
        </div>
      </div>

      <BarraFlotante
        pathname={pathname}
        onMovimiento={abrirMovimiento}
        onDeuda={() => abrirDeuda()}
      />

      <RegistroDeMovimiento abierto={movimientoAbierto} onCambiarAbierto={setMovimientoAbierto} />
      <RegistroDeDeuda
        abierto={registroDeuda.abierto}
        onCambiarAbierto={(abierto) =>
          setRegistroDeuda((actual) => ({ ...actual, abierto }))
        }
        deudaInicialId={registroDeuda.deudaId}
        accionInicial={registroDeuda.accion}
      />
    </div>
  )
}

/** PC: barra fija a la izquierda con «Registrar» arriba. */
function BarraLateral(props: {
  onMovimiento: () => void
  onDeuda: () => void
  onCerrarSesion: () => void
}) {
  return (
    <aside className="fixed inset-y-4 left-4 z-30 hidden w-60 flex-col gap-6 rounded-4xl border border-borde bg-tarjeta p-4 shadow-suave lg:flex">
      <Link to="/" className="mx-2 mt-2 flex items-center gap-2.5 rounded-full outline-none focus-visible:ring-2 focus-visible:ring-acento/50">
        <Marca className="size-9 shrink-0" />
        <span className="truncate text-lg font-semibold tracking-tight">Cuentas Claras</span>
      </Link>

      <MenuDeRegistro
        side="bottom"
        align="start"
        onMovimiento={props.onMovimiento}
        onDeuda={props.onDeuda}
      >
        <Button className="w-full">
          <Plus className="size-5" />
          Registrar
        </Button>
      </MenuDeRegistro>

      <nav aria-label="Secciones" className="flex-1">
        <ul className="space-y-1">
          {SECCIONES.map(({ ruta, nombre, Icono }) => (
            <li key={ruta}>
              <NavLink
                to={ruta}
                end={ruta === '/'}
                className={({ isActive }) =>
                  cn(
                    'flex items-center gap-3 rounded-full px-4 py-2.5 font-medium transition-colors',
                    'outline-none focus-visible:ring-2 focus-visible:ring-acento/50',
                    isActive
                      ? 'bg-hover text-texto'
                      : 'text-secundario hover:bg-hover hover:text-texto',
                  )
                }
              >
                <Icono className="size-5 shrink-0" aria-hidden="true" />
                {nombre}
              </NavLink>
            </li>
          ))}
        </ul>
      </nav>

      <div className="flex items-center justify-between gap-1">
        <Button variant="ghost" size="sm" onClick={props.onCerrarSesion}>
          <LogOut />
          Cerrar sesión
        </Button>
        <SelectorDeTema />
      </div>
    </aside>
  )
}

const ESTILO_DE_ITEM = cn(
  'flex min-w-0 flex-1 flex-col items-center gap-0.5 rounded-full py-1.5 text-[0.6875rem] transition-colors',
  'outline-none focus-visible:ring-2 focus-visible:ring-acento/50',
)

/** Celular: píldora flotante abajo, al alcance del pulgar, con «+» en el centro. */
function BarraFlotante(props: { pathname: string; onMovimiento: () => void; onDeuda: () => void }) {
  const [antes, despues] = [PRINCIPALES.slice(0, 2), PRINCIPALES.slice(2)]
  const enSecundaria = SECUNDARIAS.some((s) => props.pathname.startsWith(s.ruta))

  return (
    <nav
      aria-label="Secciones"
      className="fixed inset-x-3 bottom-[calc(env(safe-area-inset-bottom)+0.75rem)] z-30 mx-auto max-w-md rounded-full border border-borde bg-tarjeta/90 px-2 py-1.5 shadow-flotante backdrop-blur lg:hidden"
    >
      <ul className="flex items-center gap-1">
        {antes.map((seccion) => (
          <ItemDeBarra key={seccion.ruta} {...seccion} />
        ))}
        <li className="flex flex-1 justify-center">
          <MenuDeRegistro
            side="top"
            align="center"
            sideOffset={12}
            onMovimiento={props.onMovimiento}
            onDeuda={props.onDeuda}
          >
            <Button size="icon" className="size-12 [&_svg]:size-6" aria-label="Registrar">
              <Plus />
            </Button>
          </MenuDeRegistro>
        </li>
        {despues.map((seccion) => (
          <ItemDeBarra key={seccion.ruta} {...seccion} />
        ))}
        <li className="flex min-w-0 flex-1">
          <DropdownMenu>
            <DropdownMenuTrigger
              aria-label="Más secciones"
              className={cn(
                ESTILO_DE_ITEM,
                enSecundaria ? 'font-semibold text-texto' : 'text-secundario',
              )}
            >
              <IconoDeItem Icono={Ellipsis} activo={enSecundaria} />
              Más
            </DropdownMenuTrigger>
            <DropdownMenuContent side="top" align="end" sideOffset={12}>
              {SECUNDARIAS.map(({ ruta, nombre, Icono }) => (
                <DropdownMenuItem key={ruta} asChild>
                  {/* `className` como texto: el `asChild` de Radix no combina funciones. */}
                  <NavLink to={ruta} className="aria-[current=page]:font-semibold">
                    <Icono className="size-4 text-secundario" aria-hidden="true" />
                    {nombre}
                  </NavLink>
                </DropdownMenuItem>
              ))}
            </DropdownMenuContent>
          </DropdownMenu>
        </li>
      </ul>
    </nav>
  )
}

function ItemDeBarra({ ruta, nombre, Icono }: (typeof SECCIONES)[number]) {
  return (
    <li className="flex min-w-0 flex-1">
      <NavLink
        to={ruta}
        end={ruta === '/'}
        className={({ isActive }) =>
          cn(ESTILO_DE_ITEM, isActive ? 'font-semibold text-texto' : 'text-secundario')
        }
      >
        {({ isActive }) => (
          <>
            <IconoDeItem Icono={Icono} activo={isActive} />
            <span className="max-w-full truncate">{nombre}</span>
          </>
        )}
      </NavLink>
    </li>
  )
}

/** El ícono de la sección activa va sobre una píldora: no depende solo del color. */
function IconoDeItem({ Icono, activo }: { Icono: typeof Plus; activo: boolean }) {
  return (
    <span
      className={cn(
        'flex h-7 w-12 items-center justify-center rounded-full transition-colors',
        activo && 'bg-hover',
      )}
    >
      <Icono className="size-5" aria-hidden="true" />
    </span>
  )
}
