import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { type FormEvent, useId, useState } from 'react'
import { Link } from 'react-router'
import { toast } from 'sonner'

import type { components } from '../api/schema'
import { CampoMonto } from '../componentes/CampoMonto'
import { EstadoVacio } from '../componentes/EstadoVacio'
import { PuntoDeColor } from '../componentes/Paleta'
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
import { formatearCOP, montoDesdeAPI, montoParaAPI } from '../lib/dinero'
import { formatearFecha, hoy } from '../lib/fechas'

type Cuenta = components['schemas']['CuentaConSaldo']
type Transferencia = components['schemas']['TransferenciaLeida']

const CLAVE = ['transferencias']
const CLAVE_DE_CUENTAS = ['cuentas']

/** Una Transferencia cambia el saldo de dos Cuentas: tras guardar se vuelven a pedir ambas listas. */
function useRefrescar() {
  const consultas = useQueryClient()
  return () =>
    Promise.all([
      consultas.invalidateQueries({ queryKey: CLAVE }),
      consultas.invalidateQueries({ queryKey: CLAVE_DE_CUENTAS }),
    ])
}

export function Transferencias() {
  const refrescar = useRefrescar()
  // Cambia tras cada alta, para que el formulario vuelva a empezar en blanco.
  const [altas, setAltas] = useState(0)
  const cuentas = useQuery({
    queryKey: CLAVE_DE_CUENTAS,
    queryFn: () => pedir(api.GET('/cuentas')),
  })
  const transferencias = useQuery({
    queryKey: CLAVE,
    queryFn: () => pedir(api.GET('/transferencias')),
  })

  const crear = useMutation({
    mutationFn: (valores: ValoresDeTransferencia) =>
      pedir(api.POST('/transferencias', { body: valores })),
    onSuccess: async () => {
      toast.success('Transferencia registrada.')
      await refrescar()
      setAltas((n) => n + 1)
    },
    onError: (error) => toast.error(error.message),
  })

  const error = cuentas.error ?? transferencias.error

  return (
    <section className="space-y-5">
      <h1 className="text-xl font-semibold">Transferencias</h1>

      {(cuentas.isPending || transferencias.isPending) && !error && (
        <p className="text-secundario">Cargando…</p>
      )}
      {error && (
        <Alert variant="destructivo">
          <AlertDescription>{error.message}</AlertDescription>
        </Alert>
      )}

      {cuentas.data && cuentas.data.length < 2 && (
        <Card className="p-5 text-secundario">
          Una transferencia mueve plata entre dos de tus cuentas, y{' '}
          {cuentas.data.length === 0 ? 'aún no tienes ninguna' : 'solo tienes una'}.{' '}
          <Link className="font-medium text-acento-texto underline" to="/cuentas">
            Crea tus cuentas
          </Link>{' '}
          para poder registrar la primera.
        </Card>
      )}

      {cuentas.data && cuentas.data.length >= 2 && (
        <Card className="p-5">
          <h2 className="mb-4 font-semibold">Nueva transferencia</h2>
          <FormularioDeTransferencia
            key={altas}
            cuentas={cuentas.data}
            inicial={{
              cuenta_origen_id: cuentas.data[0].id,
              cuenta_destino_id: cuentas.data[1].id,
              monto: '',
              fecha: hoy(),
              descripcion: '',
            }}
            conAyuda
            textoDeGuardar="Registrar transferencia"
            enviando={crear.isPending}
            onGuardar={crear.mutate}
          />
        </Card>
      )}

      {cuentas.data && cuentas.data.length >= 2 && transferencias.data?.length === 0 && (
        <EstadoVacio>Aún no has registrado transferencias.</EstadoVacio>
      )}
      {cuentas.data && transferencias.data && transferencias.data.length > 0 && (
        <Card className="overflow-hidden p-0">
          <ul className="divide-y divide-borde">
            {transferencias.data.map((transferencia) => (
              <FilaDeTransferencia
                key={transferencia.id}
                transferencia={transferencia}
                cuentas={cuentas.data}
              />
            ))}
          </ul>
        </Card>
      )}
    </section>
  )
}

function FilaDeTransferencia(props: { transferencia: Transferencia; cuentas: Cuenta[] }) {
  const { transferencia, cuentas } = props
  const refrescar = useRefrescar()
  const [modo, setModo] = useState<'ver' | 'editar' | 'eliminar'>('ver')
  const ruta = { params: { path: { transferencia_id: transferencia.id } } }

  const editar = useMutation({
    mutationFn: (valores: ValoresDeTransferencia) =>
      pedir(api.PATCH('/transferencias/{transferencia_id}', { ...ruta, body: valores })),
    onSuccess: async () => {
      toast.success('Transferencia actualizada.')
      await refrescar()
      setModo('ver')
    },
    onError: (error) => toast.error(error.message),
  })
  const eliminar = useMutation({
    mutationFn: () => pedir(api.DELETE('/transferencias/{transferencia_id}', ruta)),
    onSuccess: async () => {
      toast.success('Transferencia eliminada.')
      await refrescar()
    },
    onError: (error) => toast.error(error.message),
  })

  function volver() {
    editar.reset()
    eliminar.reset()
    setModo('ver')
  }

  const cuentaDe = (id: string) => cuentas.find((cuenta) => cuenta.id === id)
  const nombreDe = (id: string) => {
    const cuenta = cuentaDe(id)
    if (!cuenta) return '—'
    return (
      <span className="inline-flex items-center gap-1.5">
        <PuntoDeColor color={cuenta.color} />
        {cuenta.nombre}
      </span>
    )
  }
  const origen = nombreDe(transferencia.cuenta_origen_id)
  const destino = nombreDe(transferencia.cuenta_destino_id)

  if (modo === 'editar') {
    return (
      <li className="p-5">
        <h2 className="mb-4 font-semibold">Editar transferencia</h2>
        <FormularioDeTransferencia
          cuentas={cuentas}
          inicial={{
            cuenta_origen_id: transferencia.cuenta_origen_id,
            cuenta_destino_id: transferencia.cuenta_destino_id,
            monto: montoDesdeAPI(transferencia.monto),
            fecha: transferencia.fecha,
            descripcion: transferencia.descripcion,
          }}
          textoDeGuardar="Guardar"
          enviando={editar.isPending}
          onGuardar={editar.mutate}
          onCancelar={volver}
        />
      </li>
    )
  }

  return (
    <li className="space-y-2 p-4">
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <p className="font-medium break-words">
            {origen} <span aria-hidden="true">→</span>
            <span className="sr-only">a</span> {destino}
          </p>
          <p className="text-sm text-secundario">{formatearFecha(transferencia.fecha)}</p>
        </div>
        <p className="shrink-0 font-semibold tabular-nums">{formatearCOP(transferencia.monto)}</p>
      </div>
      {transferencia.descripcion && (
        <p className="text-sm break-words text-secundario">{transferencia.descripcion}</p>
      )}

      {modo === 'ver' && (
        <div className="flex justify-end gap-2">
          <Button variant="secondary" size="sm" onClick={() => setModo('editar')}>
            Editar
          </Button>
          <Button
            variant="ghost-destructive"
            size="sm"
            onClick={() => setModo('eliminar')}
          >
            Eliminar
          </Button>
        </div>
      )}

      {modo === 'eliminar' && (
        <div className="space-y-3 border-t border-borde pt-3">
          <p className="text-sm">
            ¿Eliminar esta transferencia de <strong>{formatearCOP(transferencia.monto)}</strong> de{' '}
            {origen} a {destino}? No se puede deshacer.
          </p>
          <div className="flex justify-end gap-2">
            <Button variant="secondary" size="sm" onClick={volver} disabled={eliminar.isPending}>
              Cancelar
            </Button>
            <Button
              variant="destructive"
              size="sm"
              onClick={() => eliminar.mutate()}
              disabled={eliminar.isPending}
            >
              {eliminar.isPending ? 'Eliminando…' : 'Sí, eliminar'}
            </Button>
          </div>
        </div>
      )}
    </li>
  )
}

interface ValoresDeTransferencia {
  cuenta_origen_id: string
  cuenta_destino_id: string
  monto: string
  fecha: string
  descripcion: string
}

/** Formulario compartido por registrar y editar. */
function FormularioDeTransferencia(props: {
  cuentas: Cuenta[]
  inicial: ValoresDeTransferencia
  conAyuda?: boolean
  textoDeGuardar: string
  enviando: boolean
  onGuardar: (valores: ValoresDeTransferencia) => void
  onCancelar?: () => void
}) {
  const id = useId()
  const [valores, setValores] = useState(props.inicial)
  const [faltaMonto, setFaltaMonto] = useState(false)

  function cambiar(cambios: Partial<ValoresDeTransferencia>) {
    setValores({ ...valores, ...cambios })
  }

  function cambiarOrigen(origen: string) {
    // Origen y destino no pueden ser la misma Cuenta: elegir como origen la que era
    // destino las intercambia.
    const destino =
      origen === valores.cuenta_destino_id ? valores.cuenta_origen_id : valores.cuenta_destino_id
    cambiar({ cuenta_origen_id: origen, cuenta_destino_id: destino })
  }

  function guardar(evento: FormEvent) {
    evento.preventDefault()
    const monto = montoParaAPI(valores.monto)
    if (monto === '' || Number(monto) <= 0) {
      setFaltaMonto(true)
      return
    }
    props.onGuardar({
      ...valores,
      monto,
      descripcion: valores.descripcion.trim(),
    })
  }

  return (
    <form onSubmit={guardar} className="space-y-4">
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
        <div>
          <Label htmlFor={`${id}-origen`}>Cuenta origen</Label>
          <Select value={valores.cuenta_origen_id} onValueChange={cambiarOrigen}>
            <SelectTrigger id={`${id}-origen`}>
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              {props.cuentas.map((cuenta) => (
                <SelectItem key={cuenta.id} value={cuenta.id}>
                  <span className="inline-flex items-center gap-2">
                    <PuntoDeColor color={cuenta.color} />
                    {cuenta.nombre}
                  </span>
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>
        <div>
          <Label htmlFor={`${id}-destino`}>Cuenta destino</Label>
          <Select
            value={valores.cuenta_destino_id}
            onValueChange={(valor) => cambiar({ cuenta_destino_id: valor })}
          >
            <SelectTrigger id={`${id}-destino`}>
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              {props.cuentas
                .filter((cuenta) => cuenta.id !== valores.cuenta_origen_id)
                .map((cuenta) => (
                  <SelectItem key={cuenta.id} value={cuenta.id}>
                    <span className="inline-flex items-center gap-2">
                      <PuntoDeColor color={cuenta.color} />
                      {cuenta.nombre}
                    </span>
                  </SelectItem>
                ))}
            </SelectContent>
          </Select>
        </div>
      </div>
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
        <div>
          <Label htmlFor={`${id}-monto`}>Monto (COP)</Label>
          <CampoMonto
            id={`${id}-monto`}
            valor={valores.monto}
            onCambiar={(monto) => {
              cambiar({ monto })
              setFaltaMonto(false)
            }}
            placeholder="200.000"
            required
          />
          {faltaMonto && (
            <p className="mt-2 text-sm text-gasto" role="alert">
              Escribe un monto mayor que cero.
            </p>
          )}
        </div>
        <div>
          <Label htmlFor={`${id}-fecha`}>Fecha</Label>
          <Input
            id={`${id}-fecha`}
            type="date"
            required
            value={valores.fecha}
            onChange={(e) => cambiar({ fecha: e.target.value })}
          />
        </div>
      </div>
      <div>
        <Label htmlFor={`${id}-descripcion`}>
          Descripción <span className="font-normal text-secundario">(opcional)</span>
        </Label>
        <Input
          id={`${id}-descripcion`}
          type="text"
          placeholder="Retiro de cajero"
          maxLength={200}
          value={valores.descripcion}
          onChange={(e) => cambiar({ descripcion: e.target.value })}
        />
      </div>
      {props.conAyuda && (
        <p className="text-sm text-secundario">
          Una transferencia mueve plata entre dos de tus cuentas sin contar como ingreso ni como
          gasto. Por ejemplo, un retiro de cajero: Lulo Bank → efectivo.
        </p>
      )}
      <div className="flex justify-end gap-2">
        {props.onCancelar && (
          <Button
            variant="secondary"
            type="button"
            onClick={props.onCancelar}
            disabled={props.enviando}
          >
            Cancelar
          </Button>
        )}
        <Button type="submit" disabled={props.enviando}>
          {props.enviando ? 'Guardando…' : props.textoDeGuardar}
        </Button>
      </div>
    </form>
  )
}
