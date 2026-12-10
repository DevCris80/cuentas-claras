import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { ArrowLeft } from 'lucide-react'
import { type FormEvent, useId, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router'
import { toast } from 'sonner'

import type { components } from '../api/schema'
import { AvanceDeMeta } from '../componentes/AvanceDeMeta'
import { CampoMonto } from '../componentes/CampoMonto'
import { Cargando } from '../componentes/Cargando'
import { ConfirmarEliminacion } from '../componentes/ConfirmarEliminacion'
import { EstadoVacio } from '../componentes/EstadoVacio'
import { FormularioDeMeta, type ValoresDeMeta } from '../componentes/FormularioDeMeta'
import { PuntoDeColor } from '../componentes/Paleta'
import { PanelAdaptable } from '../componentes/PanelAdaptable'
import { Alert, AlertDescription } from '../componentes/ui/alert'
import { Button } from '../componentes/ui/button'
import { Card } from '../componentes/ui/card'
import { Input } from '../componentes/ui/input'
import { Label } from '../componentes/ui/label'
import { api, pedir } from '../lib/api'
import { CLAVES } from '../lib/consultas'
import { esNegativo, formatearCOP, montoDesdeAPI, montoParaAPI } from '../lib/dinero'
import { formatearFecha, hoy } from '../lib/fechas'

type Abono = components['schemas']['AbonoLeido']

const FECHA_MAXIMA = '9999-12-31'

export function DetalleDeMeta() {
  const { metaId = '' } = useParams()
  const navegar = useNavigate()
  const consultas = useQueryClient()
  const ruta = { params: { path: { meta_id: metaId } } }

  const meta = useQuery({
    queryKey: [...CLAVES.metas, metaId],
    queryFn: () => pedir(api.GET('/metas/{meta_id}', ruta)),
  })

  const [editandoMeta, setEditandoMeta] = useState(false)
  const [eliminandoMeta, setEliminandoMeta] = useState(false)
  const [tipoNuevo, setTipoNuevo] = useState<'abono' | 'retiro' | null>(null)

  const editarMeta = useMutation({
    mutationFn: (valores: ValoresDeMeta) =>
      pedir(api.PATCH('/metas/{meta_id}', { ...ruta, body: valores })),
    onSuccess: async () => {
      toast.success('Meta actualizada.')
      await consultas.invalidateQueries({ queryKey: CLAVES.metas })
      setEditandoMeta(false)
    },
    onError: (error) => toast.error(error.message),
  })

  const eliminarMeta = useMutation({
    mutationFn: () => pedir(api.DELETE('/metas/{meta_id}', ruta)),
    onSuccess: () => {
      setEliminandoMeta(false)
      toast.success('Meta eliminada.')
      // Solo la lista: invalidar también este detalle lo pediría de nuevo y mostraría su 404.
      consultas.removeQueries({ queryKey: CLAVES.metas, exact: true })
      navegar('/planear/metas', { replace: true })
    },
    onError: (error) => toast.error(error.message),
  })

  const crearAbono = useMutation({
    mutationFn: (valores: ValoresDeAbono) =>
      pedir(api.POST('/metas/{meta_id}/abonos', { ...ruta, body: valores })),
    onSuccess: async (_data, valores) => {
      toast.success(esNegativo(valores.monto) ? 'Retiro registrado.' : 'Abono registrado.')
      await consultas.invalidateQueries({ queryKey: CLAVES.metas })
      setTipoNuevo(null)
    },
    onError: (error) => toast.error(error.message),
  })

  return (
    <section className="space-y-4">
      <Button asChild variant="ghost" size="sm" className="-ml-3">
        <Link to="/planear/metas">
          <ArrowLeft />
          Metas
        </Link>
      </Button>

      {meta.isError && (
        <Alert variant="destructivo">
          <AlertDescription>{meta.error.message}</AlertDescription>
        </Alert>
      )}

      {meta.isPending && !meta.isError && (
        <div className="space-y-4">
          <Cargando forma="cuenta" />
          <Cargando forma="lista" />
        </div>
      )}

      {meta.data && (
        <>
          <Card className="space-y-4 p-5">
            <h1 className="flex min-w-0 items-center gap-2 text-xl font-semibold">
              <PuntoDeColor color={meta.data.color} className="size-3" />
              <span className="min-w-0 break-words">{meta.data.nombre}</span>
            </h1>
            <AvanceDeMeta meta={meta.data} />
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex flex-wrap gap-2">
                <Button size="sm" onClick={() => setTipoNuevo('abono')}>
                  Abonar
                </Button>
                <Button variant="secondary" size="sm" onClick={() => setTipoNuevo('retiro')}>
                  Retirar
                </Button>
              </div>
              <div className="flex gap-1">
                <Button variant="ghost" size="sm" onClick={() => setEditandoMeta(true)}>
                  Editar
                </Button>
                <Button
                  variant="ghost-destructive"
                  size="sm"
                  onClick={() => setEliminandoMeta(true)}
                >
                  Eliminar
                </Button>
              </div>
            </div>
          </Card>

          {meta.data.abonos.length === 0 ? (
            <EstadoVacio>Aún no has registrado abonos ni retiros en esta meta.</EstadoVacio>
          ) : (
            <Card className="overflow-hidden p-0">
              <ul className="divide-y divide-borde">
                {meta.data.abonos.map((abono) => (
                  <FilaDeAbono key={abono.id} metaId={meta.data.id} abono={abono} />
                ))}
              </ul>
            </Card>
          )}

          <PanelAdaptable
            abierto={editandoMeta}
            onCambiarAbierto={setEditandoMeta}
            ocupado={editarMeta.isPending}
            titulo="Editar meta"
          >
            {editandoMeta && (
              <FormularioDeMeta
                inicial={{
                  nombre: meta.data.nombre,
                  monto_objetivo: montoDesdeAPI(meta.data.monto_objetivo),
                  fecha_objetivo: meta.data.fecha_objetivo ?? '',
                  color: meta.data.color,
                }}
                textoDeGuardar="Guardar"
                enviando={editarMeta.isPending}
                onGuardar={editarMeta.mutate}
                onCancelar={() => setEditandoMeta(false)}
              />
            )}
          </PanelAdaptable>

          <ConfirmarEliminacion
            abierto={eliminandoMeta}
            onCambiarAbierto={setEliminandoMeta}
            titulo={`¿Eliminar la meta ${meta.data.nombre}?`}
            eliminando={eliminarMeta.isPending}
            onConfirmar={() => eliminarMeta.mutate()}
          >
            Se borran sus abonos; tus cuentas no se tocan. No se puede deshacer.
          </ConfirmarEliminacion>

          <PanelAdaptable
            abierto={tipoNuevo !== null}
            onCambiarAbierto={(abierto) => {
              if (!abierto) setTipoNuevo(null)
            }}
            ocupado={crearAbono.isPending}
            titulo={tipoNuevo === 'retiro' ? 'Nuevo retiro' : 'Nuevo abono'}
          >
            {tipoNuevo && (
              <FormularioDeAbono
                esRetiro={tipoNuevo === 'retiro'}
                inicial={{ monto: '', fecha: hoy(), nota: '' }}
                textoDeGuardar={tipoNuevo === 'retiro' ? 'Registrar retiro' : 'Registrar abono'}
                enviando={crearAbono.isPending}
                onGuardar={crearAbono.mutate}
                onCancelar={() => setTipoNuevo(null)}
              />
            )}
          </PanelAdaptable>
        </>
      )}
    </section>
  )
}

function FilaDeAbono({ metaId, abono }: { metaId: string; abono: Abono }) {
  const consultas = useQueryClient()
  const [editando, setEditando] = useState(false)
  const [eliminando, setEliminando] = useState(false)
  const esRetiro = esNegativo(abono.monto)
  const montoPositivo = abono.monto.replace(/^-/, '')
  const tipoTexto = esRetiro ? 'Retiro' : 'Abono'
  const ruta = { params: { path: { meta_id: metaId, abono_id: abono.id } } }

  const editar = useMutation({
    mutationFn: (valores: ValoresDeAbono) =>
      pedir(api.PATCH('/metas/{meta_id}/abonos/{abono_id}', { ...ruta, body: valores })),
    onSuccess: async () => {
      toast.success(`${tipoTexto} actualizado.`)
      await consultas.invalidateQueries({ queryKey: CLAVES.metas })
      setEditando(false)
    },
    onError: (error) => toast.error(error.message),
  })

  const eliminar = useMutation({
    mutationFn: () => pedir(api.DELETE('/metas/{meta_id}/abonos/{abono_id}', ruta)),
    onSuccess: async () => {
      setEliminando(false)
      toast.success(`${tipoTexto} eliminado.`)
      await consultas.invalidateQueries({ queryKey: CLAVES.metas })
    },
    onError: (error) => toast.error(error.message),
  })

  return (
    <li className="space-y-2 px-4 py-3">
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <p className="font-medium">{tipoTexto}</p>
          <p className="text-sm text-secundario">{formatearFecha(abono.fecha)}</p>
        </div>
        <p
          className={`shrink-0 font-semibold tabular-nums ${
            esRetiro ? 'text-gasto' : 'text-ingreso'
          }`}
        >
          <span aria-hidden="true">{esRetiro ? '− ' : '+ '}</span>
          <span className="sr-only">{esRetiro ? 'Retiro de ' : 'Abono de '}</span>
          {formatearCOP(montoPositivo)}
        </p>
      </div>
      {abono.nota && <p className="text-sm break-words text-secundario">{abono.nota}</p>}
      <div className="flex justify-end gap-1">
        <Button
          variant="ghost"
          size="sm"
          aria-label={`Editar ${tipoTexto.toLowerCase()} del ${formatearFecha(abono.fecha)}`}
          onClick={() => setEditando(true)}
        >
          Editar
        </Button>
        <Button
          variant="ghost-destructive"
          size="sm"
          aria-label={`Eliminar ${tipoTexto.toLowerCase()} del ${formatearFecha(abono.fecha)}`}
          onClick={() => setEliminando(true)}
        >
          Eliminar
        </Button>
      </div>

      <PanelAdaptable
        abierto={editando}
        onCambiarAbierto={setEditando}
        ocupado={editar.isPending}
        titulo={esRetiro ? 'Editar retiro' : 'Editar abono'}
      >
        {editando && (
          <FormularioDeAbono
            esRetiro={esRetiro}
            inicial={{
              monto: montoDesdeAPI(montoPositivo),
              fecha: abono.fecha,
              nota: abono.nota,
            }}
            textoDeGuardar="Guardar"
            enviando={editar.isPending}
            onGuardar={editar.mutate}
            onCancelar={() => setEditando(false)}
          />
        )}
      </PanelAdaptable>

      <ConfirmarEliminacion
        abierto={eliminando}
        onCambiarAbierto={setEliminando}
        titulo={`¿Eliminar este ${tipoTexto.toLowerCase()}?`}
        eliminando={eliminar.isPending}
        onConfirmar={() => eliminar.mutate()}
      >
        {tipoTexto} de <strong className="text-texto">{formatearCOP(montoPositivo)}</strong>, del{' '}
        {formatearFecha(abono.fecha)}. No se puede deshacer.
      </ConfirmarEliminacion>
    </li>
  )
}

interface ValoresDeAbono {
  monto: string
  fecha: string
  nota: string
}

/** Formulario compartido por registrar y editar un abono o retiro. */
function FormularioDeAbono(props: {
  esRetiro: boolean
  inicial: ValoresDeAbono
  textoDeGuardar: string
  enviando: boolean
  onGuardar: (valores: ValoresDeAbono) => void
  onCancelar: () => void
}) {
  const id = useId()
  const [valores, setValores] = useState(props.inicial)
  const [faltaMonto, setFaltaMonto] = useState(false)

  function cambiar(cambios: Partial<ValoresDeAbono>) {
    setValores({ ...valores, ...cambios })
  }

  function guardar(evento: FormEvent) {
    evento.preventDefault()
    const monto = montoParaAPI(valores.monto)
    if (monto === '' || Number(monto) <= 0) {
      setFaltaMonto(true)
      return
    }
    props.onGuardar({
      monto: props.esRetiro ? `-${monto}` : monto,
      fecha: valores.fecha,
      nota: valores.nota.trim(),
    })
  }

  return (
    <form onSubmit={guardar} className="space-y-4">
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
        <div>
          <Label htmlFor={`${id}-monto`}>Monto (COP)</Label>
          <CampoMonto
            id={`${id}-monto`}
            required
            placeholder="50.000"
            valor={valores.monto}
            onCambiar={(monto) => {
              cambiar({ monto })
              setFaltaMonto(false)
            }}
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
            max={FECHA_MAXIMA}
            value={valores.fecha}
            onChange={(e) => cambiar({ fecha: e.target.value })}
          />
        </div>
      </div>
      <div>
        <Label htmlFor={`${id}-nota`}>
          Nota <span className="font-normal text-secundario">(opcional)</span>
        </Label>
        <Input
          id={`${id}-nota`}
          type="text"
          placeholder="Ahorro de quincena"
          maxLength={200}
          value={valores.nota}
          onChange={(e) => cambiar({ nota: e.target.value })}
        />
      </div>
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
