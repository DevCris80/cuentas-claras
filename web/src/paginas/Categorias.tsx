import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { type FormEvent, useState } from 'react'
import { toast } from 'sonner'

import type { components } from '../api/schema'
import { EstadoVacio } from '../componentes/EstadoVacio'
import { Alert, AlertDescription } from '../componentes/ui/alert'
import { Button } from '../componentes/ui/button'
import { Card } from '../componentes/ui/card'
import { Input } from '../componentes/ui/input'
import { Label } from '../componentes/ui/label'
import { ToggleGroup, ToggleGroupItem } from '../componentes/ui/toggle-group'
import { api, pedir } from '../lib/api'

type Categoria = components['schemas']['CategoriaLeida']
type Tipo = components['schemas']['TipoDeCategoria']

const CLAVE = ['categorias']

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
  const categorias = useQuery({ queryKey: CLAVE, queryFn: () => pedir(api.GET('/categorias')) })

  return (
    <section className="space-y-5">
      <h1 className="text-xl font-semibold">Categorías</h1>
      <FormularioDeCategoria />
      {categorias.isPending && <p className="text-secundario">Cargando…</p>}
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

function FormularioDeCategoria() {
  const consultas = useQueryClient()
  const [nombre, setNombre] = useState('')
  const [tipo, setTipo] = useState<Tipo>('gasto')

  const crear = useMutation({
    mutationFn: (nueva: { nombre: string; tipo: Tipo }) =>
      pedir(api.POST('/categorias', { body: nueva })),
    onSuccess: async () => {
      setNombre('')
      toast.success('Categoría creada.')
      await consultas.invalidateQueries({ queryKey: CLAVE })
    },
    onError: (error) => toast.error(error.message),
  })

  function enviar(evento: FormEvent) {
    evento.preventDefault()
    crear.mutate({ nombre: nombre.trim(), tipo })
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
            onChange={(e) => {
              setNombre(e.target.value)
              crear.reset()
            }}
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
              crear.reset()
            }}
          >
            {GRUPOS.map((grupo) => (
              <ToggleGroupItem key={grupo.tipo} value={grupo.tipo}>
                {grupo.opcion}
              </ToggleGroupItem>
            ))}
          </ToggleGroup>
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
  const [modo, setModo] = useState<'ver' | 'renombrar' | 'eliminar'>('ver')
  const [nombre, setNombre] = useState(categoria.nombre)
  const ruta = { params: { path: { categoria_id: categoria.id } } }

  const renombrar = useMutation({
    mutationFn: (nuevo: string) =>
      pedir(api.PATCH('/categorias/{categoria_id}', { ...ruta, body: { nombre: nuevo } })),
    onSuccess: async () => {
      toast.success('Categoría renombrada.')
      await consultas.invalidateQueries({ queryKey: CLAVE })
      setModo('ver')
    },
    onError: (error) => toast.error(error.message),
  })
  const eliminar = useMutation({
    mutationFn: () => pedir(api.DELETE('/categorias/{categoria_id}', ruta)),
    onSuccess: async () => {
      toast.success('Categoría eliminada.')
      await consultas.invalidateQueries({ queryKey: CLAVE })
    },
    onError: (error) => toast.error(error.message),
  })

  function volver() {
    setModo('ver')
    renombrar.reset()
    eliminar.reset()
  }

  function guardar(evento: FormEvent) {
    evento.preventDefault()
    const nuevo = nombre.trim()
    if (nuevo === categoria.nombre) volver()
    else renombrar.mutate(nuevo)
  }

  if (modo === 'renombrar') {
    return (
      <li className="p-4">
        <form onSubmit={guardar} className="space-y-3">
          <Label className="sr-only" htmlFor={`nombre-${categoria.id}`}>
            Nuevo nombre de {categoria.nombre}
          </Label>
          <Input
            id={`nombre-${categoria.id}`}
            maxLength={60}
            required
            autoFocus
            value={nombre}
            onChange={(e) => {
              setNombre(e.target.value)
              renombrar.reset()
            }}
            onKeyDown={(e) => e.key === 'Escape' && volver()}
          />
          <div className="grid grid-cols-2 gap-2">
            <Button variant="secondary" type="button" onClick={volver}>
              Cancelar
            </Button>
            <Button
              type="submit"
              disabled={renombrar.isPending || nombre.trim() === ''}
            >
              {renombrar.isPending ? 'Guardando…' : 'Guardar'}
            </Button>
          </div>
        </form>
      </li>
    )
  }

  if (modo === 'eliminar') {
    return (
      <li className="space-y-3 p-4">
        <p className="break-words">
          ¿Eliminar la categoría <strong>{categoria.nombre}</strong>?
        </p>
        <div className="grid grid-cols-2 gap-2">
          <Button variant="secondary" type="button" onClick={volver}>
            Cancelar
          </Button>
          <Button
            variant="destructive"
            type="button"
            disabled={eliminar.isPending}
            onClick={() => eliminar.mutate()}
          >
            {eliminar.isPending ? 'Eliminando…' : 'Sí, eliminar'}
          </Button>
        </div>
      </li>
    )
  }

  return (
    <li className="flex items-center gap-1 py-2 pr-2 pl-4">
      <span className="min-w-0 flex-1 break-words">{categoria.nombre}</span>
      <Button
        variant="ghost"
        size="sm"
        className="shrink-0"
        type="button"
        aria-label={`Renombrar ${categoria.nombre}`}
        onClick={() => {
          setNombre(categoria.nombre)
          setModo('renombrar')
        }}
      >
        Renombrar
      </Button>
      <Button
        variant="ghost-destructive"
        size="sm"
        className="shrink-0"
        type="button"
        aria-label={`Eliminar ${categoria.nombre}`}
        onClick={() => setModo('eliminar')}
      >
        Eliminar
      </Button>
    </li>
  )
}
