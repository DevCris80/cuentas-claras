import { type FormEvent, useId, useState } from 'react'

import type { Color } from '../lib/paleta'
import { montoParaAPI } from '../lib/dinero'
import { CampoMonto } from './CampoMonto'
import { SelectorDeColor } from './Paleta'
import { Button } from './ui/button'
import { Input } from './ui/input'
import { Label } from './ui/label'

const FECHA_MAXIMA = '9999-12-31'

export interface ValoresDeMeta {
  nombre: string
  monto_objetivo: string
  fecha_objetivo: string | null
  color: Color
}

export interface CamposDeMeta {
  nombre: string
  monto_objetivo: string
  fecha_objetivo: string
  color: Color
}

/** Formulario compartido por crear y editar una `MetaDeAhorro`. */
export function FormularioDeMeta(props: {
  inicial: CamposDeMeta
  textoDeGuardar: string
  enviando: boolean
  onGuardar: (valores: ValoresDeMeta) => void
  onCancelar: () => void
}) {
  const id = useId()
  const [valores, setValores] = useState(props.inicial)
  const [faltaNombre, setFaltaNombre] = useState(false)
  const [faltaMonto, setFaltaMonto] = useState(false)

  function cambiar(cambios: Partial<CamposDeMeta>) {
    setValores({ ...valores, ...cambios })
  }

  function guardar(evento: FormEvent) {
    evento.preventDefault()
    const nombre = valores.nombre.trim()
    const monto = montoParaAPI(valores.monto_objetivo)
    if (!nombre) {
      setFaltaNombre(true)
      return
    }
    if (monto === '' || Number(monto) <= 0) {
      setFaltaMonto(true)
      return
    }
    props.onGuardar({
      nombre,
      monto_objetivo: monto,
      fecha_objetivo: valores.fecha_objetivo || null,
      color: valores.color,
    })
  }

  return (
    <form onSubmit={guardar} className="space-y-4">
      <div>
        <Label htmlFor={`${id}-nombre`}>Nombre</Label>
        <Input
          id={`${id}-nombre`}
          type="text"
          placeholder="Viaje, Fondo de emergencia…"
          required
          maxLength={80}
          value={valores.nombre}
          onChange={(e) => {
            cambiar({ nombre: e.target.value })
            setFaltaNombre(false)
          }}
        />
        {faltaNombre && (
          <p className="mt-2 text-sm text-gasto" role="alert">
            Escribe un nombre para la meta.
          </p>
        )}
      </div>
      <div>
        <p className="mb-1 text-sm font-medium text-secundario">Color</p>
        <SelectorDeColor valor={valores.color} onCambiar={(color) => cambiar({ color })} />
      </div>
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
        <div>
          <Label htmlFor={`${id}-monto`}>Monto objetivo (COP)</Label>
          <CampoMonto
            id={`${id}-monto`}
            required
            placeholder="1.500.000"
            valor={valores.monto_objetivo}
            onCambiar={(monto_objetivo) => {
              cambiar({ monto_objetivo })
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
          <Label htmlFor={`${id}-fecha`}>
            Fecha objetivo <span className="font-normal text-secundario">(opcional)</span>
          </Label>
          <Input
            id={`${id}-fecha`}
            type="date"
            max={FECHA_MAXIMA}
            value={valores.fecha_objetivo}
            onChange={(e) => cambiar({ fecha_objetivo: e.target.value })}
          />
        </div>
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
