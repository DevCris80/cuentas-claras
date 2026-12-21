import { useMutation, useQueryClient } from '@tanstack/react-query'
import { type FormEvent, useId, useState } from 'react'
import { Link } from 'react-router'
import { toast } from 'sonner'

import type { components } from '../api/schema'
import { CampoMonto } from '../componentes/CampoMonto'
import { Cargando } from '../componentes/Cargando'
import { ConfirmarEliminacion } from '../componentes/ConfirmarEliminacion'
import { EstadoVacio } from '../componentes/EstadoVacio'
import { FormularioDeDeuda } from '../componentes/FormularioDeDeuda'
import { MontoAnimado } from '../componentes/MontoAnimado'
import { NavegacionDeCuentas } from '../componentes/NavegacionDeCuentas'
import { NombreDeCuenta, SelectorDeColor } from '../componentes/Paleta'
import { PanelAdaptable } from '../componentes/PanelAdaptable'
import { Alert, AlertDescription } from '../componentes/ui/alert'
import { Button } from '../componentes/ui/button'
import { Card } from '../componentes/ui/card'
import { Input } from '../componentes/ui/input'
import { Label } from '../componentes/ui/label'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '../componentes/ui/select'
import { api, pedir } from '../lib/api'
import { CLAVES, useCuentas } from '../lib/consultas'
import {
  condicionesDeDeuda,
  cuerpoDeDeuda,
  esCuentaDeDinero,
  nombreDeTipoDeDeuda,
  TIPOS_DE_DEUDA,
  type TipoDeDeuda,
  type ValoresDeDeuda,
} from '../lib/deudas'
import { esNegativo, formatearCOP, montoDesdeAPI, montoParaAPI } from '../lib/dinero'
import { useRegistro } from '../lib/estructura'
import { formatearFecha, hoy } from '../lib/fechas'
import { type Color, colorLibre } from '../lib/paleta'

type Cuenta = components['schemas']['CuentaConSaldo']
type TipoDeCuenta = components['schemas']['TipoDeCuenta']

const TIPOS: Record<TipoDeCuenta, string> = {
  digital: 'Digital',
  efectivo: 'Efectivo',
  deuda: 'Deuda',
}

/** El saldo de una `Deuda` es negativo cuando se debe; en pantalla se muestra en positivo. */
function deudaEnPositivo(saldo: string): string {
  return saldo.startsWith('-') ? saldo.slice(1) : saldo
}

function valoresParaEditarDeuda(cuenta: Cuenta): ValoresDeDeuda {
  const deuda = cuenta.deuda
  return {
    nombre: cuenta.nombre,
    tipo_deuda: deuda?.tipo_deuda ?? 'prestamo_personal',
    saldo_inicial: montoDesdeAPI(deudaEnPositivo(cuenta.saldo_inicial)),
    fecha_saldo_inicial: cuenta.fecha_saldo_inicial,
    color: cuenta.color,
    tasa_ea: deuda?.tasa_ea != null ? String(Number((Number(deuda.tasa_ea) * 100).toFixed(4))) : '',
    cuota: deuda?.cuota != null ? montoDesdeAPI(deuda.cuota) : '',
    dia_de_pago: deuda?.dia_de_pago != null ? String(deuda.dia_de_pago) : '',
    dia_de_corte: deuda?.dia_de_corte != null ? String(deuda.dia_de_corte) : '',
    cuota_de_manejo:
      deuda?.cuota_de_manejo != null ? montoDesdeAPI(deuda.cuota_de_manejo) : '',
  }
}


export function Cuentas({ vista = 'cuentas' }: { vista?: 'cuentas' | 'deudas' }) {
  const consultas = useQueryClient()
  const [creando, setCreando] = useState(false)
  const [creandoDeuda, setCreandoDeuda] = useState(false)
  const cuentas = useCuentas()

  const crear = useMutation({
    mutationFn: (valores: ValoresDeCuenta) => pedir(api.POST('/cuentas', { body: valores })),
    onSuccess: async () => {
      toast.success('Cuenta creada.')
      await consultas.invalidateQueries({ queryKey: CLAVES.cuentas })
      setCreando(false)
    },
    onError: (error) => toast.error(error.message),
  })

  const crearDeuda = useMutation({
    mutationFn: (valores: ValoresDeDeuda) =>
      pedir(api.POST('/deudas', { body: cuerpoDeDeuda(valores) })),
    onSuccess: async () => {
      toast.success('Deuda creada.')
      await consultas.invalidateQueries({ queryKey: CLAVES.cuentas })
      setCreandoDeuda(false)
    },
    onError: (error) => toast.error(error.message),
  })

  const esDeudas = vista === 'deudas'
  const deDinero = cuentas.data?.filter(esCuentaDeDinero) ?? []
  const deudas = cuentas.data?.filter((cuenta) => cuenta.tipo === 'deuda') ?? []
  const cargada = !cuentas.isPending && !cuentas.isError
  const deudasPorTipo = (tipo: TipoDeDeuda) =>
    deudas.filter((cuenta) => cuenta.deuda?.tipo_deuda === tipo)

  return (
    <section className="space-y-4">
      <NavegacionDeCuentas />

      <div className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="text-xl font-semibold">{esDeudas ? 'Deudas' : 'Cuentas'}</h1>
        {esDeudas ? (
          <Button size="sm" onClick={() => setCreandoDeuda(true)}>
            Nueva deuda
          </Button>
        ) : (
          <Button size="sm" onClick={() => setCreando(true)}>
            Nueva cuenta
          </Button>
        )}
      </div>

      {!esDeudas && (
        <PanelAdaptable
          abierto={creando}
          onCambiarAbierto={setCreando}
          ocupado={crear.isPending}
          titulo="Nueva cuenta"
        >
          <FormularioDeCuenta
            inicial={{
              nombre: '',
              tipo: 'digital',
              saldo_inicial: '',
              fecha_saldo_inicial: hoy(),
              color: colorLibre(cuentas.data?.map((c) => c.color) ?? []),
            }}
            conTipo
            textoDeGuardar="Crear cuenta"
            enviando={crear.isPending}
            onGuardar={crear.mutate}
            onCancelar={() => setCreando(false)}
          />
        </PanelAdaptable>
      )}

      {esDeudas && (
        <PanelAdaptable
          abierto={creandoDeuda}
          onCambiarAbierto={setCreandoDeuda}
          ocupado={crearDeuda.isPending}
          titulo="Nueva deuda"
        >
          <FormularioDeDeuda
            inicial={{
              nombre: '',
              tipo_deuda: 'tarjeta_de_credito',
              saldo_inicial: '',
              fecha_saldo_inicial: hoy(),
              color: colorLibre(cuentas.data?.map((c) => c.color) ?? []),
              tasa_ea: '',
              cuota: '',
              dia_de_pago: '',
              dia_de_corte: '',
              cuota_de_manejo: '',
            }}
            textoDeGuardar="Crear deuda"
            enviando={crearDeuda.isPending}
            onGuardar={crearDeuda.mutate}
            onCancelar={() => setCreandoDeuda(false)}
          />
        </PanelAdaptable>
      )}

      {cuentas.isPending && <Cargando forma="tarjetas" />}
      {cuentas.isError && (
        <Alert variant="destructivo">
          <AlertDescription>{cuentas.error.message}</AlertDescription>
        </Alert>
      )}
      {!esDeudas && cargada && deDinero.length === 0 && (
        <EstadoVacio
          accion={<Button onClick={() => setCreando(true)}>Crear mi primera cuenta</Button>}
        >
          Aún no tienes cuentas. Crea la primera con el dinero que tienes hoy.
        </EstadoVacio>
      )}
      {esDeudas && cargada && deudas.length === 0 && (
        <EstadoVacio
          accion={<Button onClick={() => setCreandoDeuda(true)}>Crear mi primera deuda</Button>}
        >
          Aún no tienes deudas.
        </EstadoVacio>
      )}
      {!esDeudas && deDinero.length > 0 && (
        <ul className="space-y-3">
          {deDinero.map((cuenta) => (
            <li key={cuenta.id}>
              <TarjetaDeCuenta cuenta={cuenta} />
            </li>
          ))}
        </ul>
      )}
      {esDeudas && deudas.length > 0 && (
        <div className="space-y-4">
          {TIPOS_DE_DEUDA.map(({ tipo, nombre }) => {
            const delTipo = deudasPorTipo(tipo)
            if (delTipo.length === 0) return null
            return (
              <section key={tipo} aria-labelledby={`deudas-${tipo}`} className="space-y-2">
                <h2 id={`deudas-${tipo}`} className="pl-1 text-sm text-secundario">
                  {nombre}
                </h2>
                <ul className="space-y-3">
                  {delTipo.map((cuenta) => (
                    <li key={cuenta.id}>
                      <TarjetaDeDeuda cuenta={cuenta} />
                    </li>
                  ))}
                </ul>
              </section>
            )
          })}
        </div>
      )}
    </section>
  )
}

function TarjetaDeDeuda({ cuenta }: { cuenta: Cuenta }) {
  const consultas = useQueryClient()
  const { abrirDeuda } = useRegistro()
  const [eliminando, setEliminando] = useState(false)
  const deuda = cuenta.deuda

  const eliminar = useMutation({
    mutationFn: () =>
      pedir(api.DELETE('/deudas/{cuenta_id}', { params: { path: { cuenta_id: cuenta.id } } })),
    onSuccess: async () => {
      setEliminando(false)
      toast.success('Deuda eliminada.')
      await consultas.invalidateQueries({ queryKey: CLAVES.cuentas })
    },
    onError: (error) => toast.error(error.message),
  })

  const condiciones = deuda ? condicionesDeDeuda(deuda) : []

  return (
    <Card className="space-y-3 p-5">
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <h3 className="font-semibold">
            <NombreDeCuenta cuenta={cuenta} className="gap-2" punto="size-3" />
          </h3>
          {deuda && (
            <p className="text-sm text-secundario">{nombreDeTipoDeDeuda(deuda.tipo_deuda)}</p>
          )}
        </div>
        <p className="shrink-0 text-right">
          <span className="block text-sm text-secundario">Debes</span>
          <MontoAnimado
            valor={Number(deudaEnPositivo(cuenta.saldo))}
            className="text-lg font-semibold text-gasto"
          />
        </p>
      </div>
      {condiciones.length > 0 && (
        <p className="text-sm break-words text-secundario">{condiciones.join(' · ')}</p>
      )}
      <p className="text-sm text-secundario">
        Deuda inicial de {formatearCOP(deudaEnPositivo(cuenta.saldo_inicial))} al{' '}
        {formatearFecha(cuenta.fecha_saldo_inicial)}
      </p>

      <div className="flex flex-wrap justify-end gap-2">
        <Button size="sm" onClick={() => abrirDeuda({ deudaId: cuenta.id, accion: 'abono' })}>
          Registrar pago
        </Button>
        <Button asChild variant="outline" size="sm">
          <Link to={`/cuentas/${cuenta.id}`}>Ver detalle</Link>
        </Button>
        <EditarCuenta cuenta={cuenta} />
        <Button variant="ghost-destructive" size="sm" onClick={() => setEliminando(true)}>
          Eliminar
        </Button>
      </div>

      <ConfirmarEliminacion
        abierto={eliminando}
        onCambiarAbierto={setEliminando}
        titulo={`¿Eliminar la deuda ${cuenta.nombre}?`}
        eliminando={eliminar.isPending}
        onConfirmar={() => eliminar.mutate()}
      >
        No se puede deshacer.
      </ConfirmarEliminacion>
    </Card>
  )
}

function TarjetaDeCuenta({ cuenta }: { cuenta: Cuenta }) {
  const consultas = useQueryClient()
  const [eliminando, setEliminando] = useState(false)

  const eliminar = useMutation({
    mutationFn: () =>
      pedir(api.DELETE('/cuentas/{cuenta_id}', { params: { path: { cuenta_id: cuenta.id } } })),
    onSuccess: async () => {
      setEliminando(false)
      toast.success('Cuenta eliminada.')
      await consultas.invalidateQueries({ queryKey: CLAVES.cuentas })
    },
    onError: (error) => toast.error(error.message),
  })

  return (
    <Card className="space-y-3 p-5">
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <h2 className="font-semibold">
            <NombreDeCuenta cuenta={cuenta} className="gap-2" punto="size-3" />
          </h2>
          <p className="text-sm text-secundario">{TIPOS[cuenta.tipo]}</p>
        </div>
        <MontoAnimado
          valor={cuenta.saldo}
          className={`shrink-0 text-lg font-semibold ${
            esNegativo(cuenta.saldo) ? 'text-gasto' : ''
          }`}
        />
      </div>
      <p className="text-sm text-secundario">
        Saldo inicial de {formatearCOP(cuenta.saldo_inicial)} al{' '}
        {formatearFecha(cuenta.fecha_saldo_inicial)}
      </p>

      <div className="flex flex-wrap justify-end gap-2">
        <Button asChild size="sm">
          <Link to={`/transferencias?origen=${cuenta.id}`}>Transferir</Link>
        </Button>
        <Button asChild variant="outline" size="sm">
          <Link to={`/cuentas/${cuenta.id}`}>Ver detalle</Link>
        </Button>
        <EditarCuenta cuenta={cuenta} />
        <Button variant="ghost-destructive" size="sm" onClick={() => setEliminando(true)}>
          Eliminar
        </Button>
      </div>

      <ConfirmarEliminacion
        abierto={eliminando}
        onCambiarAbierto={setEliminando}
        titulo={`¿Eliminar la cuenta ${cuenta.nombre}?`}
        eliminando={eliminar.isPending}
        onConfirmar={() => eliminar.mutate()}
      >
        No se puede deshacer.
      </ConfirmarEliminacion>
    </Card>
  )
}

/** El botón «Editar» de una `Cuenta` o `Deuda`, con su formulario. */
export function EditarCuenta({ cuenta }: { cuenta: Cuenta }) {
  const consultas = useQueryClient()
  const [editando, setEditando] = useState(false)
  const esDeuda = cuenta.tipo === 'deuda'
  const ruta = { params: { path: { cuenta_id: cuenta.id } } }

  async function alGuardar() {
    toast.success(esDeuda ? 'Deuda actualizada.' : 'Cuenta actualizada.')
    await consultas.invalidateQueries({ queryKey: CLAVES.cuentas })
    setEditando(false)
  }
  const editar = useMutation({
    mutationFn: ({ nombre, saldo_inicial, fecha_saldo_inicial, color }: ValoresDeCuenta) =>
      pedir(
        api.PATCH('/cuentas/{cuenta_id}', {
          ...ruta,
          body: { nombre, saldo_inicial, fecha_saldo_inicial, color },
        }),
      ),
    onSuccess: alGuardar,
    onError: (error) => toast.error(error.message),
  })
  const editarDeuda = useMutation({
    mutationFn: (valores: ValoresDeDeuda) =>
      pedir(api.PATCH('/deudas/{cuenta_id}', { ...ruta, body: cuerpoDeDeuda(valores) })),
    onSuccess: alGuardar,
    onError: (error) => toast.error(error.message),
  })

  return (
    <>
      <Button variant="secondary" size="sm" onClick={() => setEditando(true)}>
        Editar
      </Button>
      <PanelAdaptable
        abierto={editando}
        onCambiarAbierto={setEditando}
        ocupado={editar.isPending || editarDeuda.isPending}
        titulo={esDeuda ? 'Editar deuda' : 'Editar cuenta'}
      >
        {esDeuda ? (
          <FormularioDeDeuda
            inicial={valoresParaEditarDeuda(cuenta)}
            textoDeGuardar="Guardar"
            enviando={editarDeuda.isPending}
            onGuardar={editarDeuda.mutate}
            onCancelar={() => setEditando(false)}
          />
        ) : (
          <FormularioDeCuenta
            inicial={{
              nombre: cuenta.nombre,
              tipo: cuenta.tipo,
              saldo_inicial: montoDesdeAPI(cuenta.saldo_inicial),
              fecha_saldo_inicial: cuenta.fecha_saldo_inicial,
              color: cuenta.color,
            }}
            textoDeGuardar="Guardar"
            enviando={editar.isPending}
            onGuardar={editar.mutate}
            onCancelar={() => setEditando(false)}
          />
        )}
      </PanelAdaptable>
    </>
  )
}

interface ValoresDeCuenta {
  nombre: string
  tipo: TipoDeCuenta
  saldo_inicial: string
  fecha_saldo_inicial: string
  color: Color
}

/** Formulario compartido por crear y editar. El `tipo` solo se elige al crear. */
function FormularioDeCuenta(props: {
  inicial: ValoresDeCuenta
  conTipo?: boolean
  textoDeGuardar: string
  enviando: boolean
  onGuardar: (valores: ValoresDeCuenta) => void
  onCancelar: () => void
}) {
  const id = useId()
  const [valores, setValores] = useState(props.inicial)

  function cambiar(cambios: Partial<ValoresDeCuenta>) {
    setValores({ ...valores, ...cambios })
  }

  function guardar(evento: FormEvent) {
    evento.preventDefault()
    props.onGuardar({
      ...valores,
      saldo_inicial: montoParaAPI(valores.saldo_inicial) || '0',
    })
  }

  return (
    <form onSubmit={guardar} className="space-y-4">
      <div>
        <Label htmlFor={`${id}-nombre`}>Nombre</Label>
        <Input
          id={`${id}-nombre`}
          type="text"
          placeholder="Lulo Bank, Billetera…"
          required
          maxLength={80}
          value={valores.nombre}
          onChange={(e) => cambiar({ nombre: e.target.value })}
        />
      </div>
      <div>
        <p className="mb-1 text-sm font-medium text-secundario">Color</p>
        <SelectorDeColor valor={valores.color} onCambiar={(color) => cambiar({ color })} />
      </div>
      {props.conTipo && (
        <div>
          <Label htmlFor={`${id}-tipo`}>Tipo</Label>
          <Select
            value={valores.tipo}
            onValueChange={(valor) => cambiar({ tipo: valor as TipoDeCuenta })}
          >
            <SelectTrigger id={`${id}-tipo`}>
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              {(['digital', 'efectivo'] as const).map((tipo) => (
                <SelectItem key={tipo} value={tipo}>
                  {TIPOS[tipo]}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>
      )}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
        <div>
          <Label htmlFor={`${id}-saldo`}>Saldo inicial (COP)</Label>
          <CampoMonto
            id={`${id}-saldo`}
            valor={valores.saldo_inicial}
            onCambiar={(saldo_inicial) => cambiar({ saldo_inicial })}
            permitirNegativo
          />
        </div>
        <div>
          <Label htmlFor={`${id}-fecha`}>Fecha de corte</Label>
          <Input
            id={`${id}-fecha`}
            type="date"
            required
            value={valores.fecha_saldo_inicial}
            onChange={(e) => cambiar({ fecha_saldo_inicial: e.target.value })}
          />
        </div>
      </div>
      <p className="text-sm text-secundario">
        El saldo inicial es la plata que la cuenta tenía en la fecha de corte. Solo lo que registres
        desde esa fecha cambia el saldo.
      </p>
      <div className="flex justify-end gap-2">
        <Button
          variant="secondary"
          type="button"
          onClick={props.onCancelar}
          disabled={props.enviando}
        >
          Cancelar
        </Button>
        <Button type="submit" disabled={props.enviando}>
          {props.enviando ? 'Guardando…' : props.textoDeGuardar}
        </Button>
      </div>
    </form>
  )
}
