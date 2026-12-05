import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { type FormEvent, useId, useState } from 'react'
import { Link } from 'react-router'
import { toast } from 'sonner'

import type { components } from '../api/schema'
import { CampoMonto } from '../componentes/CampoMonto'
import { EstadoVacio } from '../componentes/EstadoVacio'
import { MontoAnimado } from '../componentes/MontoAnimado'
import { PuntoDeColor, SelectorDeColor } from '../componentes/Paleta'
import { type Color, colorLibre } from '../lib/paleta'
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
import { esNegativo, formatearCOP, montoDesdeAPI, montoParaAPI } from '../lib/dinero'
import { formatearFecha, hoy } from '../lib/fechas'

type Cuenta = components['schemas']['CuentaConSaldo']
type TipoDeCuenta = components['schemas']['TipoDeCuenta']

const TIPOS: Record<TipoDeCuenta, string> = { digital: 'Digital', efectivo: 'Efectivo' }

const CLAVE = ['cuentas']

export function Cuentas() {
  const consultas = useQueryClient()
  const [creando, setCreando] = useState(false)
  const cuentas = useQuery({ queryKey: CLAVE, queryFn: () => pedir(api.GET('/cuentas')) })

  const crear = useMutation({
    mutationFn: (valores: ValoresDeCuenta) => pedir(api.POST('/cuentas', { body: valores })),
    onSuccess: async () => {
      toast.success('Cuenta creada.')
      await consultas.invalidateQueries({ queryKey: CLAVE })
      setCreando(false)
    },
    onError: (error) => toast.error(error.message),
  })

  function alternarFormulario() {
    crear.reset()
    setCreando(!creando)
  }

  return (
    <section className="space-y-4">
      <div className="flex items-center justify-between gap-3">
        <h1 className="text-xl font-semibold">Cuentas</h1>
        {!creando && (
          <Button size="sm" onClick={alternarFormulario}>
            Nueva cuenta
          </Button>
        )}
      </div>

      {creando && (
        <Card className="p-5">
          <h2 className="mb-4 font-semibold">Nueva cuenta</h2>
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
            onCancelar={alternarFormulario}
          />
        </Card>
      )}

      {cuentas.isPending && <p className="text-secundario">Cargando…</p>}
      {cuentas.isError && (
        <Alert variant="destructivo">
          <AlertDescription>{cuentas.error.message}</AlertDescription>
        </Alert>
      )}
      {cuentas.data?.length === 0 && !creando && (
        <EstadoVacio>
          Aún no tienes cuentas. Crea la primera con el dinero que tienes hoy.
        </EstadoVacio>
      )}
      {cuentas.data && cuentas.data.length > 0 && (
        <ul className="space-y-3">
          {cuentas.data.map((cuenta) => (
            <li key={cuenta.id}>
              <TarjetaDeCuenta cuenta={cuenta} />
            </li>
          ))}
        </ul>
      )}
    </section>
  )
}

function TarjetaDeCuenta({ cuenta }: { cuenta: Cuenta }) {
  const consultas = useQueryClient()
  const [modo, setModo] = useState<'ver' | 'editar' | 'eliminar'>('ver')

  const editar = useMutation({
    mutationFn: ({ nombre, saldo_inicial, fecha_saldo_inicial, color }: ValoresDeCuenta) =>
      pedir(
        api.PATCH('/cuentas/{cuenta_id}', {
          params: { path: { cuenta_id: cuenta.id } },
          body: { nombre, saldo_inicial, fecha_saldo_inicial, color },
        }),
      ),
    onSuccess: async () => {
      toast.success('Cuenta actualizada.')
      await consultas.invalidateQueries({ queryKey: CLAVE })
      setModo('ver')
    },
    onError: (error) => toast.error(error.message),
  })

  const eliminar = useMutation({
    mutationFn: () =>
      pedir(api.DELETE('/cuentas/{cuenta_id}', { params: { path: { cuenta_id: cuenta.id } } })),
    onSuccess: async () => {
      toast.success('Cuenta eliminada.')
      await consultas.invalidateQueries({ queryKey: CLAVE })
    },
    onError: (error) => toast.error(error.message),
  })

  function volver() {
    editar.reset()
    eliminar.reset()
    setModo('ver')
  }

  if (modo === 'editar') {
    return (
      <Card className="p-5">
        <h2 className="mb-4 font-semibold">Editar cuenta</h2>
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
          onCancelar={volver}
        />
      </Card>
    )
  }

  return (
    <Card className="space-y-3 p-5">
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <h2 className="flex items-center gap-2 font-semibold break-words">
            <PuntoDeColor color={cuenta.color} className="size-3" />
            {cuenta.nombre}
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

      {modo === 'ver' && (
        <div className="flex flex-wrap justify-end gap-2">
          <Button asChild variant="outline" size="sm">
            <Link to={`/cuentas/${cuenta.id}`}>Ver detalle</Link>
          </Button>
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
            ¿Eliminar la cuenta <strong>{cuenta.nombre}</strong>? No se puede deshacer.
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
    </Card>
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
              {Object.entries(TIPOS).map(([tipo, nombre]) => (
                <SelectItem key={tipo} value={tipo}>
                  {nombre}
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
