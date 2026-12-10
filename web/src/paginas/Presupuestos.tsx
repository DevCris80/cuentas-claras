import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { CircleAlert, CircleCheck, TriangleAlert } from 'lucide-react'
import { type FormEvent, useState } from 'react'
import { Link } from 'react-router'
import { toast } from 'sonner'

import type { components } from '../api/schema'
import { CampoMonto } from '../componentes/CampoMonto'
import { Cargando } from '../componentes/Cargando'
import { ConfirmarEliminacion } from '../componentes/ConfirmarEliminacion'
import { EstadoVacio } from '../componentes/EstadoVacio'
import { IconoDeCategoria } from '../componentes/Paleta'
import { PanelAdaptable } from '../componentes/PanelAdaptable'
import { Alert, AlertDescription } from '../componentes/ui/alert'
import { Button } from '../componentes/ui/button'
import { Card } from '../componentes/ui/card'
import { Label } from '../componentes/ui/label'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '../componentes/ui/select'
import { api, pedir } from '../lib/api'
import { CLAVES, useCategorias } from '../lib/consultas'
import { formatearCOP, montoDesdeAPI, montoParaAPI } from '../lib/dinero'
import { nombreDelMes } from '../lib/fechas'
import { esteMes } from '../lib/periodos'
import { cn } from '../lib/utilidades'

type Presupuesto = components['schemas']['PresupuestoLeido']
type Categoria = components['schemas']['CategoriaLeida']

/** Cada estado lleva texto e ícono además del color. */
const ESTADOS = {
  bien: { texto: 'Vas bien', Icono: CircleCheck, color: 'text-ingreso', barra: 'bg-ingreso' },
  cerca: {
    texto: 'Cerca del límite',
    Icono: TriangleAlert,
    color: 'text-(--paleta-ocre)',
    barra: 'bg-(--paleta-ocre)',
  },
  excedido: { texto: 'Excedido', Icono: CircleAlert, color: 'text-gasto', barra: 'bg-gasto' },
}

export function Presupuestos() {
  const mes = esteMes().desde
  const categorias = useCategorias()
  const presupuestos = useQuery({
    queryKey: [...CLAVES.presupuestos, mes],
    queryFn: () => pedir(api.GET('/presupuestos', { params: { query: { mes } } })),
  })
  const [creando, setCreando] = useState(false)
  const error = presupuestos.error ?? categorias.error

  const deGasto = categorias.data?.filter((c) => c.tipo === 'gasto') ?? []
  const libres = deGasto.filter(
    (c) => !presupuestos.data?.some((p) => p.categoria_id === c.id),
  )

  return (
    <section className="space-y-5">
      <div className="flex items-center justify-between gap-3">
        <h1 className="text-xl font-semibold">Presupuestos de {nombreDelMes(mes)}</h1>
        {!!presupuestos.data?.length && libres.length > 0 && (
          <Button size="sm" className="shrink-0" onClick={() => setCreando(true)}>
            Nuevo
          </Button>
        )}
      </div>

      {error ? (
        <Alert variant="destructivo">
          <AlertDescription>{error.message}</AlertDescription>
        </Alert>
      ) : !presupuestos.data || !categorias.data ? (
        <Cargando forma="lista" />
      ) : presupuestos.data.length === 0 ? (
        <EstadoVacio
          accion={
            deGasto.length > 0 ? (
              <Button onClick={() => setCreando(true)}>Crear presupuesto</Button>
            ) : (
              <Button asChild>
                <Link to="/categorias">Crear una categoría de gasto</Link>
              </Button>
            )
          }
        >
          Aún no tienes presupuestos.
        </EstadoVacio>
      ) : (
        <Card className="overflow-hidden p-0">
          <ul className="divide-y divide-borde">
            {presupuestos.data.map((presupuesto) => {
              const categoria = categorias.data.find((c) => c.id === presupuesto.categoria_id)
              return (
                categoria && (
                  <Fila key={presupuesto.id} presupuesto={presupuesto} categoria={categoria} />
                )
              )
            })}
          </ul>
        </Card>
      )}

      <PanelDeCreacion
        abierto={creando}
        onCambiarAbierto={setCreando}
        categorias={libres}
        mes={mes}
      />
    </section>
  )
}

function Avance({ de }: { de: components['schemas']['MesDePresupuesto'] }) {
  const { texto, Icono, color, barra } = ESTADOS[de.estado]
  return (
    <div className="space-y-1.5">
      <p className="text-sm text-secundario tabular-nums">
        {formatearCOP(de.gastado)} de {formatearCOP(de.limite)}
      </p>
      {/* La barra repite lo que ya dice el texto: se oculta a los lectores de pantalla. */}
      <div aria-hidden="true" className="h-2 overflow-hidden rounded-full bg-hover">
        <div
          className={cn('h-full rounded-full', barra)}
          style={{ width: `${Math.min(de.porcentaje, 100)}%` }}
        />
      </div>
      <p className={cn('flex items-center gap-1.5 text-sm font-medium', color)}>
        <Icono className="size-4 shrink-0" aria-hidden="true" />
        {texto} · {de.porcentaje} %
      </p>
    </div>
  )
}

function Fila({ presupuesto, categoria }: { presupuesto: Presupuesto; categoria: Categoria }) {
  const consultas = useQueryClient()
  const [editando, setEditando] = useState(false)
  const [eliminando, setEliminando] = useState(false)
  const [viendoHistorial, setViendoHistorial] = useState(false)
  const [limite, setLimite] = useState('')
  const ruta = { path: { presupuesto_id: presupuesto.id } }

  const editar = useMutation({
    mutationFn: () =>
      pedir(
        api.PATCH('/presupuestos/{presupuesto_id}', {
          params: ruta,
          body: { limite: montoParaAPI(limite), mes: presupuesto.mes },
        }),
      ),
    onSuccess: async () => {
      toast.success('Presupuesto actualizado.')
      await consultas.invalidateQueries({ queryKey: CLAVES.presupuestos })
      setEditando(false)
    },
    onError: (error) => toast.error(error.message),
  })
  const eliminar = useMutation({
    mutationFn: () => pedir(api.DELETE('/presupuestos/{presupuesto_id}', { params: ruta })),
    onSuccess: async () => {
      setEliminando(false)
      toast.success('Presupuesto eliminado.')
      await consultas.invalidateQueries({ queryKey: CLAVES.presupuestos })
    },
    onError: (error) => toast.error(error.message),
  })

  return (
    <li className="space-y-2 px-4 py-3">
      <div className="flex items-center gap-3">
        <IconoDeCategoria color={categoria.color} icono={categoria.icono} />
        <span className="min-w-0 flex-1 break-words font-medium">{categoria.nombre}</span>
      </div>
      <Avance de={presupuesto} />
      <div className="flex justify-end gap-1">
        <Button
          variant="ghost"
          size="sm"
          aria-label={`Historial de ${categoria.nombre}`}
          onClick={() => setViendoHistorial(true)}
        >
          Historial
        </Button>
        <Button
          variant="ghost"
          size="sm"
          aria-label={`Editar presupuesto de ${categoria.nombre}`}
          onClick={() => {
            setLimite(montoDesdeAPI(presupuesto.limite))
            setEditando(true)
          }}
        >
          Editar
        </Button>
        <Button
          variant="ghost-destructive"
          size="sm"
          aria-label={`Eliminar presupuesto de ${categoria.nombre}`}
          onClick={() => setEliminando(true)}
        >
          Eliminar
        </Button>
      </div>

      <PanelAdaptable
        abierto={editando}
        onCambiarAbierto={setEditando}
        ocupado={editar.isPending}
        titulo={`Presupuesto de ${categoria.nombre}`}
        descripcion={`El nuevo límite vale desde ${nombreDelMes(presupuesto.mes)}. Los meses anteriores conservan el suyo.`}
      >
        <form
          className="space-y-4"
          onSubmit={(evento) => {
            evento.preventDefault()
            editar.mutate()
          }}
        >
          <div>
            <Label htmlFor={`limite-${presupuesto.id}`}>Límite mensual</Label>
            <CampoMonto
              id={`limite-${presupuesto.id}`}
              required
              valor={limite}
              onCambiar={setLimite}
            />
          </div>
          <Button
            className="w-full"
            type="submit"
            disabled={editar.isPending || !(Number(montoParaAPI(limite)) > 0)}
          >
            {editar.isPending ? 'Guardando…' : 'Guardar'}
          </Button>
        </form>
      </PanelAdaptable>

      <PanelAdaptable
        abierto={viendoHistorial}
        onCambiarAbierto={setViendoHistorial}
        titulo={`Meses anteriores de ${categoria.nombre}`}
      >
        <Historial id={presupuesto.id} mes={presupuesto.mes} />
      </PanelAdaptable>

      <ConfirmarEliminacion
        abierto={eliminando}
        onCambiarAbierto={setEliminando}
        titulo={`¿Eliminar el presupuesto de ${categoria.nombre}?`}
        eliminando={eliminar.isPending}
        onConfirmar={() => eliminar.mutate()}
      >
        Se borra el límite y su historial; tus movimientos se quedan. No se puede deshacer.
      </ConfirmarEliminacion>
    </li>
  )
}

function Historial({ id, mes }: { id: string; mes: string }) {
  const detalle = useQuery({
    queryKey: [...CLAVES.presupuestos, mes, id],
    queryFn: () =>
      pedir(
        api.GET('/presupuestos/{presupuesto_id}', {
          params: { path: { presupuesto_id: id }, query: { mes } },
        }),
      ),
  })

  if (detalle.isError) {
    return (
      <Alert variant="destructivo">
        <AlertDescription>{detalle.error.message}</AlertDescription>
      </Alert>
    )
  }
  if (!detalle.data) return <Cargando forma="lista" />
  if (detalle.data.historial.length === 0) {
    return <EstadoVacio>Este es su primer mes.</EstadoVacio>
  }
  return (
    <ul className="divide-y divide-borde">
      {detalle.data.historial.map((anterior) => (
        <li key={anterior.mes} className="space-y-1 py-3">
          <p className="font-medium">
            {nombreDelMes(anterior.mes)} de {anterior.mes.slice(0, 4)}
          </p>
          <Avance de={anterior} />
        </li>
      ))}
    </ul>
  )
}

function PanelDeCreacion(props: {
  abierto: boolean
  onCambiarAbierto: (abierto: boolean) => void
  categorias: Categoria[]
  mes: string
}) {
  const consultas = useQueryClient()
  const [categoriaId, setCategoriaId] = useState('')
  const [limite, setLimite] = useState('')

  const crear = useMutation({
    mutationFn: () =>
      pedir(
        api.POST('/presupuestos', {
          body: { categoria_id: categoriaId, limite: montoParaAPI(limite), mes: props.mes },
        }),
      ),
    onSuccess: async () => {
      toast.success('Presupuesto creado.')
      await consultas.invalidateQueries({ queryKey: CLAVES.presupuestos })
      setCategoriaId('')
      setLimite('')
      props.onCambiarAbierto(false)
    },
    onError: (error) => toast.error(error.message),
  })

  function enviar(evento: FormEvent) {
    evento.preventDefault()
    crear.mutate()
  }

  return (
    <PanelAdaptable
      abierto={props.abierto}
      onCambiarAbierto={props.onCambiarAbierto}
      ocupado={crear.isPending}
      titulo="Nuevo presupuesto"
    >
      <form onSubmit={enviar} className="space-y-4">
        <div>
          <Label htmlFor="categoria-presupuesto">Categoría de gasto</Label>
          <Select value={categoriaId} onValueChange={setCategoriaId}>
            <SelectTrigger id="categoria-presupuesto">
              <SelectValue placeholder="Elige una categoría" />
            </SelectTrigger>
            <SelectContent>
              {props.categorias.map((c) => (
                <SelectItem key={c.id} value={c.id}>
                  {c.nombre}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>
        <div>
          <Label htmlFor="limite-presupuesto">Límite mensual</Label>
          <CampoMonto id="limite-presupuesto" required valor={limite} onCambiar={setLimite} />
        </div>
        <Button
          className="w-full"
          type="submit"
          disabled={crear.isPending || !categoriaId || !(Number(montoParaAPI(limite)) > 0)}
        >
          {crear.isPending ? 'Creando…' : 'Crear presupuesto'}
        </Button>
      </form>
    </PanelAdaptable>
  )
}
