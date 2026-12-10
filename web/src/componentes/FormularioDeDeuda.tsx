import { type FormEvent, useId, useState } from 'react'

import {
  type TipoDeDeuda,
  TIPOS_DE_DEUDA,
  type ValoresDeDeuda,
} from '../lib/deudas'
import { montoParaAPI } from '../lib/dinero'
import { CampoMonto } from './CampoMonto'
import { SelectorDeColor } from './Paleta'
import { Button } from './ui/button'
import { Input } from './ui/input'
import { Label } from './ui/label'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from './ui/select'

/** Formulario compartido por crear y editar una `Deuda`. */
export function FormularioDeDeuda(props: {
  inicial: ValoresDeDeuda
  textoDeGuardar: string
  enviando: boolean
  onGuardar: (valores: ValoresDeDeuda) => void
  onCancelar: () => void
}) {
  const id = useId()
  const [valores, setValores] = useState(props.inicial)
  const [faltaNombre, setFaltaNombre] = useState(false)
  const [faltaSaldo, setFaltaSaldo] = useState(false)
  const esTarjeta = valores.tipo_deuda === 'tarjeta_de_credito'

  function cambiar(cambios: Partial<ValoresDeDeuda>) {
    setValores({ ...valores, ...cambios })
  }

  function guardar(evento: FormEvent) {
    evento.preventDefault()
    const saldo = montoParaAPI(valores.saldo_inicial)
    if (!valores.nombre.trim()) {
      setFaltaNombre(true)
      return
    }
    if (saldo === '' || Number(saldo) <= 0) {
      setFaltaSaldo(true)
      return
    }
    props.onGuardar({ ...valores, nombre: valores.nombre.trim() })
  }

  return (
    <form onSubmit={guardar} className="space-y-4">
      <div>
        <Label htmlFor={`${id}-nombre`}>Nombre</Label>
        <Input
          id={`${id}-nombre`}
          type="text"
          placeholder="Visa, crédito de vivienda, Juan…"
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
            Escribe un nombre para la deuda.
          </p>
        )}
      </div>

      <div>
        <Label htmlFor={`${id}-tipo`}>Tipo de deuda</Label>
        <Select
          value={valores.tipo_deuda}
          onValueChange={(valor) => cambiar({ tipo_deuda: valor as TipoDeDeuda })}
        >
          <SelectTrigger id={`${id}-tipo`}>
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            {TIPOS_DE_DEUDA.map(({ tipo, nombre }) => (
              <SelectItem key={tipo} value={tipo}>
                {nombre}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>

      <div>
        <p className="mb-1 text-sm font-medium text-secundario">Color</p>
        <SelectorDeColor valor={valores.color} onCambiar={(color) => cambiar({ color })} />
      </div>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
        <div>
          <Label htmlFor={`${id}-saldo`}>Saldo inicial adeudado (COP)</Label>
          <CampoMonto
            id={`${id}-saldo`}
            valor={valores.saldo_inicial}
            onCambiar={(saldo_inicial) => {
              cambiar({ saldo_inicial })
              setFaltaSaldo(false)
            }}
          />
          {faltaSaldo && (
            <p className="mt-2 text-sm text-gasto" role="alert">
              Escribe cuánto debes hoy.
            </p>
          )}
        </div>
        <div>
          <Label htmlFor={`${id}-fecha`}>Fecha del saldo</Label>
          <Input
            id={`${id}-fecha`}
            type="date"
            required
            value={valores.fecha_saldo_inicial}
            onChange={(e) => cambiar({ fecha_saldo_inicial: e.target.value })}
          />
        </div>
      </div>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
        <div>
          <Label htmlFor={`${id}-tasa`}>
            Tasa E.A. (%) <span className="font-normal text-secundario">(opcional)</span>
          </Label>
          <Input
            id={`${id}-tasa`}
            type="number"
            min="0"
            step="0.01"
            inputMode="decimal"
            placeholder="24,5"
            value={valores.tasa_ea}
            onChange={(e) => cambiar({ tasa_ea: e.target.value })}
          />
        </div>
        <div>
          <Label htmlFor={`${id}-cuota`}>
            Cuota mensual <span className="font-normal text-secundario">(opcional)</span>
          </Label>
          <CampoMonto
            id={`${id}-cuota`}
            valor={valores.cuota}
            onCambiar={(cuota) => cambiar({ cuota })}
          />
        </div>
      </div>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
        <div>
          <Label htmlFor={`${id}-pago`}>
            Día de pago <span className="font-normal text-secundario">(opcional)</span>
          </Label>
          <Input
            id={`${id}-pago`}
            type="number"
            min="1"
            max="31"
            step="1"
            placeholder="15"
            value={valores.dia_de_pago}
            onChange={(e) => cambiar({ dia_de_pago: e.target.value })}
          />
        </div>
        {esTarjeta && (
          <div>
            <Label htmlFor={`${id}-corte`}>
              Día de corte <span className="font-normal text-secundario">(opcional)</span>
            </Label>
            <Input
              id={`${id}-corte`}
              type="number"
              min="1"
              max="31"
              step="1"
              placeholder="20"
              value={valores.dia_de_corte}
              onChange={(e) => cambiar({ dia_de_corte: e.target.value })}
            />
          </div>
        )}
      </div>

      {esTarjeta && (
        <div>
          <Label htmlFor={`${id}-manejo`}>
            Cuota de manejo <span className="font-normal text-secundario">(opcional)</span>
          </Label>
          <CampoMonto
            id={`${id}-manejo`}
            valor={valores.cuota_de_manejo}
            onCambiar={(cuota_de_manejo) => cambiar({ cuota_de_manejo })}
          />
        </div>
      )}

      <p className="text-sm text-secundario">
        El saldo se guarda como deuda: lo que escribas aquí se resta de tu dinero disponible y se
        muestra como «Debes».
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
