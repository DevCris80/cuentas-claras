import { useQuery } from '@tanstack/react-query'
import { ArrowRight, Plus } from 'lucide-react'
import { type ReactNode, useId } from 'react'
import { Link } from 'react-router'

import type { components } from '../api/schema'
import { Cargando } from '../componentes/Cargando'
import { AvanceDeBolsillo } from '../componentes/AvanceDeBolsillo'
import { AvanceDePresupuesto } from '../componentes/AvanceDePresupuesto'
import { CuotaDeManejo } from '../componentes/CuotaDeManejo'
import { EstadoVacio } from '../componentes/EstadoVacio'
import { MontoAnimado } from '../componentes/MontoAnimado'
import { MovimientoEnLista } from '../componentes/MovimientoEnLista'
import { IconoDeCategoria, PuntoDeColor } from '../componentes/Paleta'
import { Alert, AlertDescription } from '../componentes/ui/alert'
import { Button } from '../componentes/ui/button'
import { Card } from '../componentes/ui/card'
import { api, pedir } from '../lib/api'
import { CLAVES, useCategorias, useCuentas } from '../lib/consultas'
import { formatearCOP, sumarMontos } from '../lib/dinero'
import { useAbrirRegistro } from '../lib/estructura'
import { formatearFecha, hoy, nombreDelMes } from '../lib/fechas'
import { esteMes } from '../lib/periodos'

type Cuenta = components['schemas']['CuentaConSaldo']
type Categoria = components['schemas']['CategoriaLeida']
type Movimiento = components['schemas']['MovimientoLeido']
type Resumen = components['schemas']['Resumen']
type Presupuesto = components['schemas']['PresupuestoLeido']
type Bolsillo = components['schemas']['BolsilloLeido']

/** Cuántos Movimientos recientes se ven en el inicio; el resto está en Movimientos. */
const RECIENTES = 5

/** El saldo de una `Deuda` es negativo cuando se debe; en pantalla se muestra en positivo. */
function deudaEnPositivo(saldo: string): string {
  return saldo.startsWith('-') ? saldo.slice(1) : saldo
}

/** La entrada de la app: el saldo de todas las Cuentas, el mes en curso y lo último registrado. */
export function Inicio() {
  const abrirRegistro = useAbrirRegistro()
  const mes = esteMes()

  // Las mismas claves que las otras pantallas: comparten caché y se refrescan juntas.
  const cuentas = useCuentas()
  const categorias = useCategorias()
  const resumen = useQuery({
    queryKey: [...CLAVES.reportes, mes.desde, mes.hasta],
    queryFn: () => pedir(api.GET('/reportes/resumen', { params: { query: mes } })),
    staleTime: 0,
    refetchOnMount: 'always',
  })
  const movimientos = useQuery({
    queryKey: [...CLAVES.movimientos, 'recientes'],
    queryFn: () =>
      pedir(api.GET('/movimientos', { params: { query: { limite: RECIENTES } } })),
  })

  const alertas = useQuery({
    queryKey: [...CLAVES.presupuestos, 'alertas', mes.desde],
    queryFn: () =>
      pedir(api.GET('/presupuestos/alertas', { params: { query: { mes: mes.desde } } })),
    staleTime: 0,
    refetchOnMount: 'always',
  })

  const bolsillos = useQuery({
    queryKey: [...CLAVES.bolsillos, 'alertas'],
    queryFn: () => pedir(api.GET('/bolsillos/alertas')),
    staleTime: 0,
    refetchOnMount: 'always',
  })

  // Bajo la clave de las cuentas: pagar, gastar o atender la cuota la refresca.
  const deudas = useQuery({
    queryKey: [...CLAVES.cuentas, 'alertas-de-deuda', hoy()],
    queryFn: () => pedir(api.GET('/deudas/alertas', { params: { query: { hoy: hoy() } } })),
    staleTime: 0,
    refetchOnMount: 'always',
  })

  const error =
    deudas.error ??
    cuentas.error ??
    categorias.error ??
    resumen.error ??
    movimientos.error ??
    alertas.error ??
    bolsillos.error
  const listo =
    cuentas.data &&
    categorias.data &&
    resumen.data &&
    movimientos.data &&
    alertas.data &&
    bolsillos.data &&
    deudas.data

  return (
    <section className="isolate">
      <ManchasDeFondo />
      <h1 className="sr-only">Inicio</h1>

      {error ? (
        <Alert variant="destructivo">
          <AlertDescription>{error.message}</AlertDescription>
        </Alert>
      ) : !listo ? (
        <Cargando forma="inicio" />
      ) : cuentas.data.length === 0 ? (
        <EstadoVacio
          className="mt-6 max-w-lg"
          accion={
            <Button asChild>
              <Link to="/cuentas">Crear mi primera cuenta</Link>
            </Button>
          }
        >
          Todo empieza con una cuenta: el efectivo que llevas o la del banco.
        </EstadoVacio>
      ) : (
        <div className="grid gap-x-10 gap-y-8 pt-2 lg:grid-cols-[minmax(0,6fr)_minmax(0,5fr)] lg:pt-6">
          <div className="space-y-8">
            <SaldoTotal
              cuentas={cuentas.data}
              onRegistrar={movimientos.data.length > 0 ? abrirRegistro : undefined}
            />
            {deudas.data.length > 0 && <AlertasDeDeudas deudas={deudas.data} />}
            {alertas.data.length > 0 && (
              <Alertas alertas={alertas.data} categorias={categorias.data} />
            )}
            {bolsillos.data.length > 0 && <AlertasDeBolsillos bolsillos={bolsillos.data} />}
            <MesEnCurso resumen={resumen.data} />
          </div>
          <Recientes
            movimientos={movimientos.data}
            categorias={categorias.data}
            cuentas={cuentas.data}
            onRegistrar={abrirRegistro}
          />
        </div>
      )}
    </section>
  )
}

/**
 * Manchas difuminadas que flotan detrás del contenido. Solo esta pantalla las lleva; se
 * quedan quietas con `prefers-reduced-motion`.
 */
function ManchasDeFondo() {
  return (
    <div aria-hidden="true" className="pointer-events-none fixed inset-0 -z-10 overflow-hidden">
      <div className="absolute -top-24 -right-20 size-80 rounded-full bg-resalte opacity-45 blur-3xl animate-flotar motion-reduce:animate-none dark:opacity-15 lg:right-10 lg:size-[28rem]" />
      <div className="absolute top-1/3 -left-28 size-72 rounded-full bg-acento-suave opacity-30 blur-3xl animate-flotar [animation-delay:-2s] motion-reduce:animate-none dark:opacity-15 lg:left-56" />
      <div className="absolute -bottom-24 right-1/4 size-64 rounded-full bg-resalte opacity-30 blur-3xl animate-flotar [animation-delay:-4s] motion-reduce:animate-none dark:opacity-10" />
    </div>
  )
}

/** El total disponible suma solo las `Cuenta`s de dinero; lo que se debe va aparte. */
function SaldoTotal(props: { cuentas: Cuenta[]; onRegistrar?: () => void }) {
  const cuentasDeDinero = props.cuentas.filter(
    (cuenta) => cuenta.tipo === 'digital' || cuenta.tipo === 'efectivo',
  )
  const deudas = props.cuentas.filter((cuenta) => cuenta.tipo === 'deuda')
  const total = sumarMontos(cuentasDeDinero.map((cuenta) => cuenta.saldo))
  const totalAdeudado = sumarMontos(deudas.map((cuenta) => cuenta.saldo))
  const negativo = Number(total) < 0
  const debe = Number(totalAdeudado) < 0
  const cantidad = cuentasDeDinero.length

  return (
    <div className="space-y-5">
      <div>
        <p className="text-sm font-medium text-secundario">
          Saldo disponible{' '}
          <Link
            to="/cuentas"
            className="rounded-full underline-offset-4 outline-none hover:underline focus-visible:ring-2 focus-visible:ring-acento/50"
          >
            en {cantidad} {cantidad === 1 ? 'cuenta' : 'cuentas'}
          </Link>
        </p>
        <p
          className={`text-5xl font-semibold tracking-tight break-words lg:text-6xl ${
            negativo ? 'text-gasto' : ''
          }`}
        >
          <MontoAnimado valor={total} />
        </p>
        {debe && (
          <p className="mt-2 text-sm text-secundario">
            Debes{' '}
            <Link
              to="/cuentas"
              className="rounded-full font-semibold text-gasto underline-offset-4 outline-none hover:underline focus-visible:ring-2 focus-visible:ring-acento/50"
            >
              <MontoAnimado valor={Number(deudaEnPositivo(totalAdeudado))} />
            </Link>{' '}
            en {deudas.length} {deudas.length === 1 ? 'deuda' : 'deudas'}.
          </p>
        )}
      </div>
      {/* En PC ya está arriba en la barra lateral. */}
      {props.onRegistrar && (
        <Button size="lg" className="lg:hidden" onClick={props.onRegistrar}>
          <Plus className="size-5" />
          Registrar movimiento
        </Button>
      )}
    </div>
  )
}

/** Los Presupuestos del mes al 80 % o más. Sin ninguno, la sección no existe. */
function Alertas(props: { alertas: Presupuesto[]; categorias: Categoria[] }) {
  return (
    <SeccionDeAlertas
      titulo="Presupuestos por revisar"
      ruta="/planear"
      enlace="Ver presupuestos"
    >
      {props.alertas.map((alerta) => {
        const categoria = props.categorias.find((c) => c.id === alerta.categoria_id)
        return (
          categoria && (
            <li key={alerta.id} className="space-y-2 px-4 py-3">
              <div className="flex items-center gap-3">
                <IconoDeCategoria color={categoria.color} icono={categoria.icono} />
                <p className="min-w-0 font-medium break-words">{categoria.nombre}</p>
              </div>
              <AvanceDePresupuesto de={alerta} />
            </li>
          )
        )
      })}
    </SeccionDeAlertas>
  )
}

/** Las `Deuda`s con pago en los próximos 3 días o cuota de manejo por registrar. */
function AlertasDeDeudas({ deudas }: { deudas: components['schemas']['CuentaDeDeuda'][] }) {
  return (
    <SeccionDeAlertas titulo="Deudas por atender" ruta="/cuentas" enlace="Ver deudas">
      {deudas.map((cuenta) => (
        <li key={cuenta.id} className="space-y-2 px-4 py-3">
          <div className="flex items-center gap-2">
            <PuntoDeColor color={cuenta.color} className="size-3" />
            <Link
              to={`/cuentas/${cuenta.id}`}
              className="min-w-0 font-medium break-words underline-offset-4 hover:underline"
            >
              {cuenta.nombre}
            </Link>
          </div>
          {cuenta.deuda?.pago_proximo && (
            <div className="flex flex-wrap items-center justify-between gap-2">
              <p className="text-sm text-secundario">
                Paga antes del {formatearFecha(cuenta.deuda.pago_proximo)}
                {cuenta.deuda.corte && ` · ${formatearCOP(cuenta.deuda.corte.a_pagar)}`}
              </p>
              <Button variant="secondary" size="sm" asChild>
                <Link to={`/transferencias?destino=${cuenta.id}`}>Registrar pago</Link>
              </Button>
            </div>
          )}
          <CuotaDeManejo cuenta={cuenta} />
        </li>
      ))}
    </SeccionDeAlertas>
  )
}

/** Los Bolsillos cuyo Ciclo actual va en el 80 % o más. */
function AlertasDeBolsillos({ bolsillos }: { bolsillos: Bolsillo[] }) {
  return (
    <SeccionDeAlertas
      titulo="Bolsillos por revisar"
      ruta="/planear/bolsillos"
      enlace="Ver bolsillos"
    >
      {bolsillos.map((bolsillo) => (
        <li key={bolsillo.id} className="space-y-2 px-4 py-3">
          <div className="flex items-center gap-2">
            <PuntoDeColor color={bolsillo.color} className="size-3" />
            <p className="min-w-0 font-medium break-words">{bolsillo.nombre}</p>
          </div>
          <AvanceDeBolsillo ciclo={bolsillo.ciclo} />
        </li>
      ))}
    </SeccionDeAlertas>
  )
}

function SeccionDeAlertas(props: {
  titulo: string
  ruta: string
  enlace: string
  children: ReactNode
}) {
  const id = useId()
  return (
    <section aria-labelledby={id}>
      <div className="mb-2 flex min-h-9 items-center justify-between gap-2 pl-1">
        <h2 id={id} className="text-sm font-semibold text-secundario">
          {props.titulo}
        </h2>
        <Button variant="ghost" size="sm" asChild>
          <Link to={props.ruta}>
            {props.enlace}
            <ArrowRight />
          </Link>
        </Button>
      </div>
      <Card className="overflow-hidden p-0">
        <ul className="divide-y divide-borde">{props.children}</ul>
      </Card>
    </section>
  )
}

/** Lo gastado manda; lo ingresado va al lado, más pequeño. */
function MesEnCurso({ resumen }: { resumen: Resumen }) {
  const mes = nombreDelMes(resumen.desde)
  const vacio = Number(resumen.total_gastos) === 0 && Number(resumen.total_ingresos) === 0

  return (
    <Card className="rounded-4xl p-6">
      <div className="mb-4 flex items-center justify-between gap-3">
        <h2 className="font-semibold">En {mes}</h2>
        <Button variant="ghost" size="sm" asChild>
          <Link to="/reportes">
            Ver reporte
            <ArrowRight />
          </Link>
        </Button>
      </div>
      {vacio ? (
        <p className="text-secundario">Este mes aún no hay gastos ni ingresos.</p>
      ) : (
        // Cuadrícula de dos filas: las etiquetas quedan a una altura y los montos sobre una línea.
        <dl className="grid auto-cols-[minmax(0,max-content)] grid-flow-col grid-rows-[auto_auto] items-baseline gap-x-10">
          <div className="contents">
            <dt className="text-sm text-secundario">Gastado</dt>
            <dd className="text-3xl font-semibold break-words text-gasto">
              <span aria-hidden="true">− </span>
              <MontoAnimado valor={resumen.total_gastos} />
            </dd>
          </div>
          <div className="contents">
            <dt className="text-sm text-secundario">Ingresado</dt>
            <dd className="text-lg font-semibold break-words text-ingreso">
              <span aria-hidden="true">+ </span>
              <MontoAnimado valor={resumen.total_ingresos} />
            </dd>
          </div>
        </dl>
      )}
    </Card>
  )
}

function Recientes(props: {
  movimientos: Movimiento[]
  categorias: Categoria[]
  cuentas: Cuenta[]
  onRegistrar: () => void
}) {
  return (
    <section aria-labelledby="titulo-recientes">
      <div className="mb-2 flex min-h-9 items-center justify-between gap-2 pl-1">
        <h2 id="titulo-recientes" className="text-sm font-semibold text-secundario">
          Lo último
        </h2>
        {props.movimientos.length > 0 && (
          <Button variant="ghost" size="sm" asChild>
            <Link to="/movimientos">
              Ver todos
              <ArrowRight />
            </Link>
          </Button>
        )}
      </div>
      {props.movimientos.length === 0 ? (
        <EstadoVacio
          accion={
            <Button variant="secondary" onClick={props.onRegistrar}>
              <Plus className="size-5" />
              Registrar el primero
            </Button>
          }
        >
          Aún no hay movimientos. El primero puede ser el café de hoy.
        </EstadoVacio>
      ) : (
        <Card className="overflow-hidden p-0">
          <ul className="divide-y divide-borde">
            {props.movimientos.map((movimiento) => (
              <MovimientoEnLista
                key={movimiento.id}
                movimiento={movimiento}
                categoria={props.categorias.find((c) => c.id === movimiento.categoria_id)}
                cuenta={props.cuentas.find((c) => c.id === movimiento.cuenta_id)}
              />
            ))}
          </ul>
        </Card>
      )}
    </section>
  )
}
