import { type FormEvent, useId, useState } from 'react'

import type { components } from '../api/schema'
import { useCuentas } from '../lib/consultas'
import { montoParaAPI } from '../lib/dinero'
import type { Color } from '../lib/paleta'
import { CampoMonto } from './CampoMonto'
import { NombreDeCuenta, SelectorDeColor } from './Paleta'
import { Button } from './ui/button'
import { Input } from './ui/input'
import { Label } from './ui/label'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from './ui/select'
import { ToggleGroup, ToggleGroupItem } from './ui/toggle-group'

export interface CamposDeBolsillo {
  nombre: string
  categoria_id: string
  color: Color
  cuenta_ids: string[]
  /** Como se escribe en el campo; vacío si no hay recarga inicial. */
  recarga_inicial: string
}

/**
 * Formulario de crear y editar un `Bolsillo`. Con `categorias` es el de crear: la `Categoría`
 * y la recarga inicial no se pueden cambiar después.
 */
export function FormularioDeBolsillo(props: {
  inicial: CamposDeBolsillo
  categorias?: components['schemas']['CategoriaLeida'][]
  textoDeGuardar: string
  enviando: boolean
  onGuardar: (valores: CamposDeBolsillo) => void
  onCancelar: () => void
}) {
  const id = useId()
  const cuentas = useCuentas()
  const [valores, setValores] = useState(props.inicial)

  function cambiar(cambios: Partial<CamposDeBolsillo>) {
    setValores({ ...valores, ...cambios })
  }

  function guardar(evento: FormEvent) {
    evento.preventDefault()
    props.onGuardar({ ...valores, nombre: valores.nombre.trim() })
  }

  return (
    <form onSubmit={guardar} className="space-y-4">
      <div>
        <Label htmlFor={`${id}-nombre`}>Nombre</Label>
        <Input
          id={`${id}-nombre`}
          placeholder="Comida de mis papás"
          required
          maxLength={80}
          value={valores.nombre}
          onChange={(e) => cambiar({ nombre: e.target.value })}
        />
      </div>
      {props.categorias && (
        <div>
          <Label htmlFor={`${id}-categoria`}>Categoría de gasto</Label>
          <Select
            value={valores.categoria_id}
            onValueChange={(categoria_id) => cambiar({ categoria_id })}
          >
            <SelectTrigger id={`${id}-categoria`}>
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
      )}
      <div>
        <p className="mb-1 text-sm font-medium text-secundario">Color</p>
        <SelectorDeColor valor={valores.color} onCambiar={(color) => cambiar({ color })} />
      </div>
      {!!cuentas.data?.length && (
        <div>
          <p className="mb-1 text-sm font-medium text-secundario">
            Cuentas sugeridas <span className="font-normal">(opcional)</span>
          </p>
          <ToggleGroup
            type="multiple"
            value={valores.cuenta_ids}
            aria-label="Cuentas sugeridas"
            className="flex w-full flex-wrap"
            onValueChange={(cuenta_ids) => cambiar({ cuenta_ids })}
          >
            {cuentas.data.map((cuenta) => (
              <ToggleGroupItem
                key={cuenta.id}
                value={cuenta.id}
                className="h-auto min-h-10 max-w-full py-1.5 break-words whitespace-normal"
              >
                <NombreDeCuenta cuenta={cuenta} />
              </ToggleGroupItem>
            ))}
          </ToggleGroup>
        </div>
      )}
      {props.categorias && (
        <div>
          <Label htmlFor={`${id}-recarga`}>
            Recarga inicial <span className="font-normal text-secundario">(opcional)</span>
          </Label>
          <CampoMonto
            id={`${id}-recarga`}
            placeholder="200.000"
            valor={valores.recarga_inicial}
            onCambiar={(recarga_inicial) => cambiar({ recarga_inicial })}
          />
        </div>
      )}
      <div className="flex justify-end gap-2">
        <Button
          variant="secondary"
          type="button"
          onClick={props.onCancelar}
          disabled={props.enviando}
        >
          Cancelar
        </Button>
        <Button
          type="submit"
          disabled={
            props.enviando ||
            !valores.nombre.trim() ||
            !valores.categoria_id ||
            // Vacía o cero es «sin recarga inicial»; lo demás tiene que ser un monto.
            Number(montoParaAPI(valores.recarga_inicial)) < 0
          }
        >
          {props.enviando ? 'Guardando…' : props.textoDeGuardar}
        </Button>
      </div>
    </form>
  )
}
