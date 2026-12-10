import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { type FormEvent, useState } from 'react'
import { toast } from 'sonner'

import type { components } from '../api/schema'
import { Cargando } from '../componentes/Cargando'
import { ConfirmarEliminacion } from '../componentes/ConfirmarEliminacion'
import { EstadoVacio } from '../componentes/EstadoVacio'
import { IconoDeCategoria, SelectorDeColor, SelectorDeIcono } from '../componentes/Paleta'
import { PanelAdaptable } from '../componentes/PanelAdaptable'
import { Alert, AlertDescription } from '../componentes/ui/alert'
import { Button } from '../componentes/ui/button'
import { Card } from '../componentes/ui/card'
import { Input } from '../componentes/ui/input'
import { Label } from '../componentes/ui/label'
import { ToggleGroup, ToggleGroupItem } from '../componentes/ui/toggle-group'
import { api, pedir } from '../lib/api'
import { CLAVES, useCategorias } from '../lib/consultas'
import { type Color, colorLibre, type Icono, ICONOS_DE } from '../lib/paleta'
import { esteMes } from '../lib/periodos'

type Categoria = components['schemas']['CategoriaLeida']
type Tipo = components['schemas']['TipoDeCategoria']

const GRUPOS: { tipo: Tipo; titulo: string; opcion: string; vacio: string }[] = [
  { tipo: 'gasto', titulo: 'Gastos', opcion: 'Gasto', vacio: 'Aún no tienes categorías de gasto.' },
  {
    tipo: 'ingreso',
    titulo: 'Ingresos',
    opcion: 'Ingreso',
    vacio: 'Aún no tienes categorías de ingreso.',
  },
]

export function Categorias() {
  const categorias = useCategorias()

  return (
    <section className="space-y-5">
      <h1 className="text-xl font-semibold">Categorías</h1>
      <FormularioDeCategoria usados={categorias.data?.map((c) => c.color) ?? []} />
      {categorias.isPending && <Cargando forma="lista" />}
      {categorias.isError && (
        <Alert variant="destructivo">
          <AlertDescription>{categorias.error.message}</AlertDescription>
        </Alert>
      )}
      {categorias.data &&
        GRUPOS.map((grupo) => {
          const delGrupo = categorias.data.filter((c) => c.tipo === grupo.tipo)
          return (
            <section key={grupo.tipo} aria-labelledby={`grupo-${grupo.tipo}`}>
              <h2
                id={`grupo-${grupo.tipo}`}
                className="mb-2 px-1 text-sm font-semibold text-secundario"
              >
                {grupo.titulo}
              </h2>
              {delGrupo.length === 0 ? (
                <EstadoVacio>{grupo.vacio}</EstadoVacio>
              ) : (
                <Card className="overflow-hidden p-0">
                  <ul className="divide-y divide-borde">
                    {delGrupo.map((categoria) => (
                      <FilaDeCategoria key={categoria.id} categoria={categoria} />
                    ))}
                  </ul>
                </Card>
              )}
            </section>
          )
        })}
    </section>
  )
}

function FormularioDeCategoria({ usados }: { usados: Color[] }) {
  const consultas = useQueryClient()
  const [nombre, setNombre] = useState('')
  const [tipo, setTipo] = useState<Tipo>('gasto')
  // Sin elegir, la categoría nueva toma el primer color que nadie usa.
  const [color, setColor] = useState<Color | null>(null)
  const [icono, setIcono] = useState<Icono>('etiqueta')
  const colorElegido = color ?? colorLibre(usados)

  const crear = useMutation({
    mutationFn: (nueva: { nombre: string; tipo: Tipo; color: Color; icono: Icono }) =>
      pedir(api.POST('/categorias', { body: nueva })),
    onSuccess: async () => {
      setNombre('')
      setColor(null)
      setIcono('etiqueta')
      toast.success('Categoría creada.')
      await consultas.invalidateQueries({ queryKey: CLAVES.categorias })
    },
    onError: (error) => toast.error(error.message),
  })

  function enviar(evento: FormEvent) {
    evento.preventDefault()
    crear.mutate({ nombre: nombre.trim(), tipo, color: colorElegido, icono })
  }

  return (
    <Card className="p-5">
      <form onSubmit={enviar} className="space-y-4">
        <div>
          <Label htmlFor="nombre-categoria">Nueva categoría</Label>
          <Input
            id="nombre-categoria"
            placeholder="Por ejemplo, Comida"
            maxLength={60}
            required
            value={nombre}
            onChange={(e) => setNombre(e.target.value)}
          />
        </div>
        <div>
          <p className="mb-1 text-sm font-medium text-secundario">Tipo</p>
          <ToggleGroup
            type="single"
            value={tipo}
            aria-label="Tipo de categoría"
            className="grid w-full grid-cols-2"
            onValueChange={(valor) => {
              if (!valor) return
              setTipo(valor as Tipo)
              if (!ICONOS_DE[valor as Tipo].includes(icono)) setIcono('etiqueta')
            }}
          >
            {GRUPOS.map((grupo) => (
              <ToggleGroupItem key={grupo.tipo} value={grupo.tipo}>
                {grupo.opcion}
              </ToggleGroupItem>
            ))}
          </ToggleGroup>
        </div>
        <div className="grid grid-cols-[6rem_1fr] gap-2">
          <div className="min-w-0">
            <p className="mb-1 text-sm font-medium text-secundario">Color</p>
            <SelectorDeColor valor={colorElegido} onCambiar={setColor} />
          </div>
          <div className="min-w-0">
            <p className="mb-1 text-sm font-medium text-secundario">Ícono</p>
            <SelectorDeIcono
              valor={icono}
              tipo={tipo}
              color={colorElegido}
              onCambiar={setIcono}
            />
          </div>
        </div>
        <Button className="w-full" type="submit" disabled={crear.isPending || nombre.trim() === ''}>
          {crear.isPending ? 'Creando…' : 'Crear categoría'}
        </Button>
      </form>
    </Card>
  )
}

function FilaDeCategoria({ categoria }: { categoria: Categoria }) {
  const consultas = useQueryClient()
  const [editando, setEditando] = useState(false)
  const [eliminando, setEliminando] = useState(false)
  const [nombre, setNombre] = useState(categoria.nombre)
  const [color, setColor] = useState(categoria.color)
  const [icono, setIcono] = useState(categoria.icono)
  const ruta = { params: { path: { categoria_id: categoria.id } } }
  const mes = esteMes().desde
  const presupuestos = useQuery({
    queryKey: [...CLAVES.presupuestos, mes],
    queryFn: () => pedir(api.GET('/presupuestos', { params: { query: { mes } } })),
    enabled: eliminando && categoria.tipo === 'gasto',
  })
  // Mientras no se sepa (cargando o con error) se avisa en condicional: borrar no se deshace.
  const avisoDePresupuesto = !presupuestos.data
    ? 'Si tiene un presupuesto, también se borra. '
    : presupuestos.data.some((p) => p.categoria_id === categoria.id) &&
      'También se borra su presupuesto. '

  const editar = useMutation({
    mutationFn: (cambios: { nombre: string; color: Color; icono: Icono }) =>
      pedir(api.PATCH('/categorias/{categoria_id}', { ...ruta, body: cambios })),
    onSuccess: async () => {
      toast.success('Categoría actualizada.')
      await consultas.invalidateQueries({ queryKey: CLAVES.categorias })
      setEditando(false)
    },
    onError: (error) => toast.error(error.message),
  })
  const eliminar = useMutation({
    mutationFn: () => pedir(api.DELETE('/categorias/{categoria_id}', ruta)),
    onSuccess: async () => {
      setEliminando(false)
      toast.success('Categoría eliminada.')
      await Promise.all([
        consultas.invalidateQueries({ queryKey: CLAVES.categorias }),
        consultas.invalidateQueries({ queryKey: CLAVES.presupuestos }),
      ])
    },
    onError: (error) => toast.error(error.message),
  })

  function guardar(evento: FormEvent) {
    evento.preventDefault()
    const nuevo = nombre.trim()
    const sinCambios =
      nuevo === categoria.nombre && color === categoria.color && icono === categoria.icono
    if (sinCambios) {
      setEditando(false)
      return
    }
    editar.mutate({ nombre: nuevo, color, icono })
  }

  return (
    <li className="flex items-center gap-3 py-2 pr-2 pl-3">
      <IconoDeCategoria color={categoria.color} icono={categoria.icono} />
      <span className="min-w-0 flex-1 break-words">{categoria.nombre}</span>
      <Button
        variant="ghost"
        size="sm"
        className="shrink-0"
        type="button"
        aria-label={`Editar ${categoria.nombre}`}
        onClick={() => {
          setNombre(categoria.nombre)
          setColor(categoria.color)
          setIcono(categoria.icono)
          setEditando(true)
        }}
      >
        Editar
      </Button>
      <Button
        variant="ghost-destructive"
        size="sm"
        className="shrink-0"
        type="button"
        aria-label={`Eliminar ${categoria.nombre}`}
        onClick={() => setEliminando(true)}
      >
        Eliminar
      </Button>

      <PanelAdaptable
        abierto={editando}
        onCambiarAbierto={setEditando}
        ocupado={editar.isPending}
        titulo="Editar categoría"
      >
        <form onSubmit={guardar} className="space-y-4">
          <div>
            <Label htmlFor={`nombre-${categoria.id}`}>Nombre</Label>
            <Input
              id={`nombre-${categoria.id}`}
              maxLength={60}
              required
              value={nombre}
              onChange={(e) => setNombre(e.target.value)}
            />
          </div>
          <div className="grid grid-cols-[6rem_1fr] gap-2">
            <div className="min-w-0">
              <p className="mb-1 text-sm font-medium text-secundario">Color</p>
              <SelectorDeColor
                valor={color}
                onCambiar={setColor}
                etiqueta={`Color de ${categoria.nombre}`}
              />
            </div>
            <div className="min-w-0">
              <p className="mb-1 text-sm font-medium text-secundario">Ícono</p>
              <SelectorDeIcono
                valor={icono}
                tipo={categoria.tipo}
                color={color}
                onCambiar={setIcono}
              />
            </div>
          </div>
          <div className="grid grid-cols-2 gap-2">
            <Button
              variant="secondary"
              type="button"
              disabled={editar.isPending}
              onClick={() => setEditando(false)}
            >
              Cancelar
            </Button>
            <Button type="submit" disabled={editar.isPending || nombre.trim() === ''}>
              {editar.isPending ? 'Guardando…' : 'Guardar'}
            </Button>
          </div>
        </form>
      </PanelAdaptable>

      <ConfirmarEliminacion
        abierto={eliminando}
        onCambiarAbierto={setEliminando}
        titulo={`¿Eliminar la categoría ${categoria.nombre}?`}
        eliminando={eliminar.isPending}
        onConfirmar={() => eliminar.mutate()}
      >
        {categoria.tipo === 'gasto' && avisoDePresupuesto}
        No se puede deshacer.
      </ConfirmarEliminacion>
    </li>
  )
}
