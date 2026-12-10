import { type FormEvent, useId, useState } from 'react'

import type { Color } from '../lib/paleta'
import { montoParaAPI } from '../lib/dinero'
import { FECHA_MAXIMA } from '../lib/fechas'
import { CampoMonto } from './CampoMonto'
import { SelectorDeColor } from './Paleta'
import { AvisoDeMonto, BotonesDeFormulario } from './PartesDeFormulario'
import { Input } from './ui/input'
import { Label } from './ui/label'

export interface ValoresDeMeta {
  nombre: string
  /** `null`: ahorro sin meta. */
  monto_objetivo: string | null
  fecha_objetivo: string | null
  color: Color
  /** Solo al crear: lo que ya estaba ahorrado. */
  ahorrado?: string
}

export interface CamposDeMeta {
  nombre: string
  monto_objetivo: string
  fecha_objetivo: string
  color: Color
  /** Con él, el formulario pide lo ya ahorrado (solo al crear). */
  ahorrado?: string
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
  const conAhorrado = props.inicial.ahorrado !== undefined

  function cambiar(cambios: Partial<CamposDeMeta>) {
    setValores({ ...valores, ...cambios })
  }

  function guardar(evento: FormEvent) {
    evento.preventDefault()
    const nombre = valores.nombre.trim()
    const monto = montoParaAPI(valores.monto_objetivo)
    const ahorrado = montoParaAPI(valores.ahorrado ?? '')
    if (!nombre) {
      setFaltaNombre(true)
      return
    }
    // Vacío es un ahorro sin meta; con fecha objetivo, el monto hace falta.
    if ((monto !== '' && Number(monto) <= 0) || (monto === '' && valores.fecha_objetivo)) {
      setFaltaMonto(true)
      return
    }
    props.onGuardar({
      nombre,
      monto_objetivo: monto || null,
      fecha_objetivo: valores.fecha_objetivo || null,
      color: valores.color,
      ...(conAhorrado && Number(ahorrado) > 0 && { ahorrado }),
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
          <Label htmlFor={`${id}-monto`}>
            Monto objetivo <span className="font-normal text-secundario">(opcional)</span>
          </Label>
          <CampoMonto
            id={`${id}-monto`}
            placeholder="1.500.000"
            valor={valores.monto_objetivo}
            onCambiar={(monto_objetivo) => {
              cambiar({ monto_objetivo })
              setFaltaMonto(false)
            }}
          />
          {faltaMonto &&
            (valores.monto_objetivo ? (
              <AvisoDeMonto />
            ) : (
              <p className="mt-2 text-sm text-gasto" role="alert">
                Con fecha objetivo, escribe cuánto quieres ahorrar.
              </p>
            ))}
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
            onChange={(e) => {
              cambiar({ fecha_objetivo: e.target.value })
              setFaltaMonto(false)
            }}
          />
        </div>
      </div>
      <p className="text-sm text-secundario">
        Sin monto objetivo es un ahorro sin meta: solo lleva la cuenta de lo que tienes.
      </p>
      {conAhorrado && (
        <div>
          <Label htmlFor={`${id}-ahorrado`}>
            Ya tengo ahorrado <span className="font-normal text-secundario">(opcional)</span>
          </Label>
          <CampoMonto
            id={`${id}-ahorrado`}
            placeholder="0"
            valor={valores.ahorrado ?? ''}
            onCambiar={(ahorrado) => cambiar({ ahorrado })}
          />
        </div>
      )}
      <BotonesDeFormulario
        textoDeGuardar={props.textoDeGuardar}
        enviando={props.enviando}
        onCancelar={props.onCancelar}
      />
    </form>
  )
}
