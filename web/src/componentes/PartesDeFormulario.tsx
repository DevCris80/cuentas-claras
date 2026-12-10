import { Button } from './ui/button'

export function AvisoDeMonto() {
  return (
    <p className="mt-2 text-sm text-gasto" role="alert">
      Escribe un monto mayor que cero.
    </p>
  )
}

export function BotonesDeFormulario(props: {
  textoDeGuardar: string
  enviando: boolean
  onCancelar: () => void
}) {
  return (
    <div className="flex justify-end gap-2">
      <Button variant="secondary" type="button" onClick={props.onCancelar} disabled={props.enviando}>
        Cancelar
      </Button>
      <Button type="submit" disabled={props.enviando}>
        {props.enviando ? 'Guardando…' : props.textoDeGuardar}
      </Button>
    </div>
  )
}
