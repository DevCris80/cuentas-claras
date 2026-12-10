import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { ArrowLeft } from 'lucide-react'
import { useId, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router'
import { toast } from 'sonner'

import type { components } from '../api/schema'
import { AvanceDeBolsillo } from '../componentes/AvanceDeBolsillo'
import { Cargando } from '../componentes/Cargando'
import { ConfirmarEliminacion } from '../componentes/ConfirmarEliminacion'
import { EstadoVacio } from '../componentes/EstadoVacio'
import { type CamposDeBolsillo, FormularioDeBolsillo } from '../componentes/FormularioDeBolsillo'
import { NombreDeCuenta, PuntoDeColor } from '../componentes/Paleta'
import { PanelAdaptable } from '../componentes/PanelAdaptable'
import { RecargaDeBolsillo } from '../componentes/RecargaDeBolsillo'
import { Alert, AlertDescription } from '../componentes/ui/alert'
import { Button } from '../componentes/ui/button'
import { Card } from '../componentes/ui/card'
import { Input } from '../componentes/ui/input'
import { Label } from '../componentes/ui/label'
import { ToggleGroup, ToggleGroupItem } from '../componentes/ui/toggle-group'
import { api, pedir } from '../lib/api'
import { CLAVES, useCategorias, useCuentas } from '../lib/consultas'
import { formatearCOP } from '../lib/dinero'
import { formatearFecha, hoy } from '../lib/fechas'

type Ciclo = components['schemas']['CicloLeido']

export function DetalleDeBolsillo() {
  const { bolsilloId = '' } = useParams()
  const navegar = useNavigate()
  const consultas = useQueryClient()
  const categorias = useCategorias()
  const cuentas = useCuentas()
  const ruta = { params: { path: { bolsillo_id: bolsilloId } } }
  const bolsillo = useQuery({
    queryKey: [...CLAVES.bolsillos, bolsilloId],
    queryFn: () => pedir(api.GET('/bolsillos/{bolsillo_id}', ruta)),
  })

  const [editando, setEditando] = useState(false)
  const [cerrando, setCerrando] = useState(false)
  const [eliminando, setEliminando] = useState(false)
  const [recargaPorEliminar, setRecargaPorEliminar] = useState<components['schemas']['RecargaLeida'] | null>(null)

  const editar = useMutation({
    mutationFn: ({ nombre, color, cuenta_ids }: CamposDeBolsillo) =>
      pedir(
        api.PATCH('/bolsillos/{bolsillo_id}', { ...ruta, body: { nombre, color, cuenta_ids } }),
      ),
    onSuccess: async () => {
      toast.success('Bolsillo actualizado.')
      await consultas.invalidateQueries({ queryKey: CLAVES.bolsillos })
      setEditando(false)
    },
    onError: (error) => toast.error(error.message),
  })

  const eliminar = useMutation({
    mutationFn: () => pedir(api.DELETE('/bolsillos/{bolsillo_id}', ruta)),
    onSuccess: () => {
      setEliminando(false)
      toast.success('Bolsillo eliminado.')
      // Solo la lista: invalidar también este detalle lo pediría de nuevo y mostraría su 404.
      consultas.removeQueries({ queryKey: CLAVES.bolsillos, exact: true })
      // Sus gastos quedaron sin vínculo.
      void consultas.invalidateQueries({ queryKey: CLAVES.movimientos })
      navegar('/planear/bolsillos', { replace: true })
    },
    onError: (error) => toast.error(error.message),
  })

  const eliminarRecarga = useMutation({
    mutationFn: (recarga_id: string) =>
      pedir(
        api.DELETE('/bolsillos/{bolsillo_id}/recargas/{recarga_id}', {
          params: { path: { bolsillo_id: bolsilloId, recarga_id } },
        }),
      ),
    onSuccess: async () => {
      toast.success('Recarga eliminada.')
      await consultas.invalidateQueries({ queryKey: CLAVES.bolsillos })
      setRecargaPorEliminar(null)
    },
    onError: (error) => toast.error(error.message),
  })

  const datos = bolsillo.data
  const sugeridas = cuentas.data?.filter((c) => datos?.cuenta_ids.includes(c.id)) ?? []

  return (
    <section className="space-y-4">
      <Button asChild variant="ghost" size="sm" className="-ml-3">
        <Link to="/planear/bolsillos">
          <ArrowLeft />
          Bolsillos
        </Link>
      </Button>

      {bolsillo.isError && (
        <Alert variant="destructivo">
          <AlertDescription>{bolsillo.error.message}</AlertDescription>
        </Alert>
      )}

      {bolsillo.isPending && (
        <div className="space-y-4">
          <Cargando forma="cuenta" />
          <Cargando forma="lista" />
        </div>
      )}

      {datos && (
        <>
          <Card className="space-y-4 p-5">
            <div className="space-y-1">
              <h1 className="flex min-w-0 items-center gap-2 text-xl font-semibold">
                <PuntoDeColor color={datos.color} className="size-3" />
                <span className="min-w-0 break-words">{datos.nombre}</span>
              </h1>
              <p className="text-sm text-secundario">
                {categorias.data?.find((c) => c.id === datos.categoria_id)?.nombre} · ciclo desde
                el {formatearFecha(datos.ciclo.fecha_inicio)}
              </p>
              {sugeridas.length > 0 && (
                <p className="flex flex-wrap items-center gap-x-3 text-sm text-secundario">
                  Cuentas sugeridas:
                  {sugeridas.map((c) => (
                    <NombreDeCuenta key={c.id} cuenta={c} />
                  ))}
                </p>
              )}
            </div>
            <AvanceDeBolsillo ciclo={datos.ciclo} />
            <Arrastre ciclo={datos.ciclo} />
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex flex-wrap gap-2">
                <RecargaDeBolsillo bolsillo={datos} />
                <Button variant="secondary" size="sm" onClick={() => setCerrando(true)}>
                  Cerrar ciclo
                </Button>
              </div>
              <div className="flex gap-1">
                <Button variant="ghost" size="sm" onClick={() => setEditando(true)}>
                  Editar
                </Button>
                <Button variant="ghost-destructive" size="sm" onClick={() => setEliminando(true)}>
                  Eliminar
                </Button>
              </div>
            </div>
          </Card>

          {datos.recargas.length > 0 && (
            <>
              <h2 className="font-semibold">Recargas de este ciclo</h2>
              <Card className="overflow-hidden p-0">
                <ul className="divide-y divide-borde">
                  {datos.recargas.map((recarga) => (
                    <li key={recarga.id} className="flex items-center gap-3 px-4 py-2">
                      <span className="text-sm text-secundario">
                        {formatearFecha(recarga.fecha)}
                      </span>
                      <span className="ml-auto font-medium tabular-nums">
                        {formatearCOP(Number(recarga.monto))}
                      </span>
                      {recarga.movimiento_id ? (
                        // Se revierte editando o eliminando el ingreso.
                        <span className="text-sm text-secundario">De un ingreso</span>
                      ) : (
                        <Button
                          variant="ghost-destructive"
                          size="sm"
                          aria-label={`Eliminar la recarga del ${formatearFecha(recarga.fecha)}`}
                          onClick={() => setRecargaPorEliminar(recarga)}
                        >
                          Eliminar
                        </Button>
                      )}
                    </li>
                  ))}
                </ul>
              </Card>
            </>
          )}

          <h2 className="font-semibold">Ciclos cerrados</h2>
          {datos.historial.length === 0 ? (
            <EstadoVacio>Todavía no has cerrado ningún ciclo.</EstadoVacio>
          ) : (
            <Card className="overflow-hidden p-0">
              <ul className="divide-y divide-borde">
                {datos.historial.map((ciclo) => (
                  <li key={ciclo.fecha_inicio} className="space-y-2 px-4 py-3">
                    <p className="font-medium">
                      {formatearFecha(ciclo.fecha_inicio)} al{' '}
                      {formatearFecha(ciclo.fecha_cierre ?? ciclo.fecha_inicio)}
                    </p>
                    <AvanceDeBolsillo ciclo={ciclo} />
                    <Arrastre ciclo={ciclo} />
                  </li>
                ))}
              </ul>
            </Card>
          )}

          <PanelAdaptable
            abierto={editando}
            onCambiarAbierto={setEditando}
            ocupado={editar.isPending}
            titulo="Editar bolsillo"
          >
            {editando && (
              <FormularioDeBolsillo
                inicial={{
                  nombre: datos.nombre,
                  categoria_id: datos.categoria_id,
                  color: datos.color,
                  cuenta_ids: datos.cuenta_ids,
                  recarga_inicial: '',
                  fecha_inicio: datos.ciclo.fecha_inicio,
                }}
                textoDeGuardar="Guardar"
                enviando={editar.isPending}
                onGuardar={editar.mutate}
                onCancelar={() => setEditando(false)}
              />
            )}
          </PanelAdaptable>

          <CierreDeCiclo
            bolsilloId={datos.id}
            ciclo={datos.ciclo}
            abierto={cerrando}
            onCambiarAbierto={setCerrando}
          />

          <ConfirmarEliminacion
            abierto={recargaPorEliminar !== null}
            onCambiarAbierto={(abierto) => !abierto && setRecargaPorEliminar(null)}
            titulo="¿Eliminar la recarga?"
            eliminando={eliminarRecarga.isPending}
            onConfirmar={() => recargaPorEliminar && eliminarRecarga.mutate(recargaPorEliminar.id)}
          >
            {recargaPorEliminar && (
              <>
                Recarga de{' '}
                <strong className="text-texto">
                  {formatearCOP(Number(recargaPorEliminar.monto))}
                </strong>
                , del {formatearFecha(recargaPorEliminar.fecha)}. El cupo de este ciclo baja en
                ese monto. No se puede deshacer.
              </>
            )}
          </ConfirmarEliminacion>

          <ConfirmarEliminacion
            abierto={eliminando}
            onCambiarAbierto={setEliminando}
            titulo={`¿Eliminar el bolsillo ${datos.nombre}?`}
            eliminando={eliminar.isPending}
            onConfirmar={() => eliminar.mutate()}
          >
            Se borran sus ciclos y recargas; tus movimientos se quedan. No se puede deshacer.
          </ConfirmarEliminacion>
        </>
      )}
    </section>
  )
}

/** Lo que el `Ciclo` recibió del anterior, si recibió algo. */
function Arrastre({ ciclo }: { ciclo: Ciclo }) {
  const monto = Number(ciclo.arrastre)
  if (monto === 0) return null
  return (
    <p className="text-sm text-secundario tabular-nums">
      Incluye un {monto > 0 ? 'sobrante' : 'faltante'} de {formatearCOP(Math.abs(monto))} del ciclo
      anterior.
    </p>
  )
}

function CierreDeCiclo(props: {
  bolsilloId: string
  ciclo: Ciclo
  abierto: boolean
  onCambiarAbierto: (abierto: boolean) => void
}) {
  const id = useId()
  const consultas = useQueryClient()
  // Un ciclo abierto hoy por un cierre empieza mañana: no se puede cerrar antes.
  const porDefecto = hoy() < props.ciclo.fecha_inicio ? props.ciclo.fecha_inicio : hoy()
  const [fecha, setFecha] = useState('')
  const [arrastrar, setArrastrar] = useState(false)
  const disponible = Number(props.ciclo.disponible)

  function cambiarAbierto(abierto: boolean) {
    if (!abierto) {
      setFecha('')
      setArrastrar(false)
    }
    props.onCambiarAbierto(abierto)
  }

  const cerrar = useMutation({
    mutationFn: () =>
      pedir(
        api.POST('/bolsillos/{bolsillo_id}/cierres', {
          params: { path: { bolsillo_id: props.bolsilloId } },
          body: { fecha_cierre: fecha || porDefecto, arrastrar },
        }),
      ),
    onSuccess: async () => {
      toast.success('Ciclo cerrado.')
      await consultas.invalidateQueries({ queryKey: CLAVES.bolsillos })
      cambiarAbierto(false)
    },
    onError: (error) => toast.error(error.message),
  })

  return (
    <PanelAdaptable
      abierto={props.abierto}
      onCambiarAbierto={cambiarAbierto}
      ocupado={cerrar.isPending}
      titulo="Cerrar ciclo"
      descripcion="El siguiente ciclo empieza al día siguiente. No se puede deshacer."
    >
      <form
        className="space-y-4"
        onSubmit={(evento) => {
          evento.preventDefault()
          cerrar.mutate()
        }}
      >
        <div>
          <Label htmlFor={`${id}-fecha`}>Fecha de cierre</Label>
          <Input
            id={`${id}-fecha`}
            type="date"
            required
            min={props.ciclo.fecha_inicio}
            max="2100-12-31"
            value={fecha || porDefecto}
            onChange={(e) => setFecha(e.target.value)}
          />
        </div>
        {disponible !== 0 && (
          <div>
            <p className="mb-1 text-sm font-medium text-secundario">
              {disponible > 0 ? 'Sobran' : 'Faltan'} {formatearCOP(Math.abs(disponible))}
            </p>
            <ToggleGroup
              type="single"
              value={arrastrar ? 'si' : 'no'}
              aria-label="Qué hacer con lo que quedó"
              className="grid w-full grid-cols-2"
              onValueChange={(valor) => valor && setArrastrar(valor === 'si')}
            >
              <ToggleGroupItem value="no">Empezar de cero</ToggleGroupItem>
              <ToggleGroupItem value="si">Pasar al siguiente</ToggleGroupItem>
            </ToggleGroup>
          </div>
        )}
        <Button className="w-full" type="submit" disabled={cerrar.isPending}>
          {cerrar.isPending ? 'Cerrando…' : 'Cerrar ciclo'}
        </Button>
      </form>
    </PanelAdaptable>
  )
}
