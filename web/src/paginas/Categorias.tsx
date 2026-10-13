import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { type FormEvent, useState } from 'react'

import type { components } from '../api/schema'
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
      <h1 className="text-xl font-bold">Categorías</h1>
      <FormularioDeCategoria />
      {categorias.isPending && <p className="text-slate-500">Cargando…</p>}
      {categorias.isError && (
        <p className="aviso-error" role="alert">
          {categorias.error.message}
        </p>
      )}
      {categorias.data &&
        GRUPOS.map((grupo) => {
          const delGrupo = categorias.data.filter((c) => c.tipo === grupo.tipo)
          return (
            <section key={grupo.tipo} aria-labelledby={`grupo-${grupo.tipo}`}>
              <h2
                id={`grupo-${grupo.tipo}`}
                className="mb-2 px-1 text-sm font-semibold tracking-wide text-slate-500 uppercase"
              >
                {grupo.titulo}
              </h2>
              {delGrupo.length === 0 ? (
                <p className="tarjeta text-slate-500">{grupo.vacio}</p>
              ) : (
                <ul className="tarjeta divide-y divide-slate-100 p-0">
                  {delGrupo.map((categoria) => (
                    <FilaDeCategoria key={categoria.id} categoria={categoria} />
                  ))}
                </ul>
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
    onSuccess: () => {
      setNombre('')
      return consultas.invalidateQueries({ queryKey: CLAVE })
    },
  })

  function enviar(evento: FormEvent) {
    evento.preventDefault()
    crear.mutate({ nombre: nombre.trim(), tipo })
  }

  return (
    <form onSubmit={enviar} className="tarjeta space-y-4">
      <div>
        <label className="etiqueta" htmlFor="nombre-categoria">
          Nueva categoría
        </label>
        <input
          id="nombre-categoria"
          className="campo"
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
      <fieldset>
        <legend className="etiqueta">Tipo</legend>
        <div className="grid grid-cols-2 gap-2">
          {GRUPOS.map((grupo) => (
            <label key={grupo.tipo} className="cursor-pointer">
              <input
                className="peer sr-only"
                type="radio"
                name="tipo-categoria"
                value={grupo.tipo}
                checked={tipo === grupo.tipo}
                onChange={() => {
                  setTipo(grupo.tipo)
                  crear.reset()
                }}
              />
              <span className="block rounded-lg border border-slate-300 bg-white px-3 py-2.5 text-center font-medium text-slate-700 peer-checked:border-teal-700 peer-checked:bg-teal-50 peer-checked:text-teal-800 peer-focus-visible:ring-2 peer-focus-visible:ring-teal-600/40">
                {grupo.opcion}
              </span>
            </label>
          ))}
        </div>
      </fieldset>
      {crear.isError && (
        <p className="aviso-error" role="alert">
          {crear.error.message}
        </p>
      )}
      <button
        className="boton w-full"
        type="submit"
        disabled={crear.isPending || nombre.trim() === ''}
      >
        {crear.isPending ? 'Creando…' : 'Crear categoría'}
      </button>
    </form>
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
      await consultas.invalidateQueries({ queryKey: CLAVE })
      setModo('ver')
    },
  })
  const eliminar = useMutation({
    mutationFn: () => pedir(api.DELETE('/categorias/{categoria_id}', ruta)),
    onSuccess: () => consultas.invalidateQueries({ queryKey: CLAVE }),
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
      <li className="p-3">
        <form onSubmit={guardar} className="space-y-2">
          <label className="sr-only" htmlFor={`nombre-${categoria.id}`}>
            Nuevo nombre de {categoria.nombre}
          </label>
          <input
            id={`nombre-${categoria.id}`}
            className="campo"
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
          {renombrar.isError && (
            <p className="aviso-error" role="alert">
              {renombrar.error.message}
            </p>
          )}
          <div className="grid grid-cols-2 gap-2">
            <button className="boton-secundario" type="button" onClick={volver}>
              Cancelar
            </button>
            <button
              className="boton"
              type="submit"
              disabled={renombrar.isPending || nombre.trim() === ''}
            >
              {renombrar.isPending ? 'Guardando…' : 'Guardar'}
            </button>
          </div>
        </form>
      </li>
    )
  }

  if (modo === 'eliminar') {
    return (
      <li className="space-y-2 p-3">
        <p className="break-words">
          ¿Eliminar la categoría <strong>{categoria.nombre}</strong>?
        </p>
        {eliminar.isError && (
          <p className="aviso-error" role="alert">
            {eliminar.error.message}
          </p>
        )}
        <div className="grid grid-cols-2 gap-2">
          <button className="boton-secundario" type="button" onClick={volver}>
            Cancelar
          </button>
          <button
            className="boton-peligro border border-red-200 py-2.5 text-base"
            type="button"
            disabled={eliminar.isPending}
            onClick={() => eliminar.mutate()}
          >
            {eliminar.isPending ? 'Eliminando…' : 'Sí, eliminar'}
          </button>
        </div>
      </li>
    )
  }

  return (
    <li className="flex items-center gap-1 py-1.5 pr-1.5 pl-4">
      <span className="min-w-0 flex-1 break-words">{categoria.nombre}</span>
      <button
        className="shrink-0 rounded-lg px-3 py-2 text-sm font-medium text-teal-700 hover:bg-teal-50"
        type="button"
        aria-label={`Renombrar ${categoria.nombre}`}
        onClick={() => {
          setNombre(categoria.nombre)
          setModo('renombrar')
        }}
      >
        Renombrar
      </button>
      <button
        className="boton-peligro shrink-0"
        type="button"
        aria-label={`Eliminar ${categoria.nombre}`}
        onClick={() => setModo('eliminar')}
      >
        Eliminar
      </button>
    </li>
  )
}
