import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useId, useState } from 'react'
import { toast } from 'sonner'

import { api, pedir } from '../lib/api'
import { CLAVES } from '../lib/consultas'
import { montoParaAPI } from '../lib/dinero'
import { hoy } from '../lib/fechas'
import { CampoMonto } from './CampoMonto'
import { PanelAdaptable } from './PanelAdaptable'
import { Button } from './ui/button'
import { Label } from './ui/label'

/** El botón «Recargar» de un `Bolsillo` y su panel: amplía el cupo del `Ciclo` actual. */
export function RecargaDeBolsillo({ bolsillo }: { bolsillo: { id: string; nombre: string } }) {
  const id = useId()
  const consultas = useQueryClient()
  const [abierto, setAbierto] = useState(false)
  const [monto, setMonto] = useState('')

  const recargar = useMutation({
    mutationFn: () =>
      pedir(
        api.POST('/bolsillos/{bolsillo_id}/recargas', {
          params: { path: { bolsillo_id: bolsillo.id } },
          body: { monto: montoParaAPI(monto), fecha: hoy() },
        }),
      ),
    onSuccess: async () => {
      toast.success('Bolsillo recargado.')
      await consultas.invalidateQueries({ queryKey: CLAVES.bolsillos })
      setAbierto(false)
    },
    onError: (error) => toast.error(error.message),
  })

  return (
    <>
      <Button
        size="sm"
        aria-label={`Recargar ${bolsillo.nombre}`}
        onClick={() => {
          setMonto('')
          setAbierto(true)
        }}
      >
        Recargar
      </Button>
      <PanelAdaptable
        abierto={abierto}
        onCambiarAbierto={setAbierto}
        ocupado={recargar.isPending}
        titulo={`Recargar ${bolsillo.nombre}`}
        descripcion="Se suma al cupo del ciclo actual. No cambia el saldo de tus cuentas."
      >
        <form
          className="space-y-4"
          onSubmit={(evento) => {
            evento.preventDefault()
            recargar.mutate()
          }}
        >
          <div>
            <Label htmlFor={`${id}-monto`}>Monto (COP)</Label>
            <CampoMonto id={`${id}-monto`} required valor={monto} onCambiar={setMonto} />
          </div>
          <Button
            className="w-full"
            type="submit"
            disabled={recargar.isPending || !(Number(montoParaAPI(monto)) > 0)}
          >
            {recargar.isPending ? 'Guardando…' : 'Recargar'}
          </Button>
        </form>
      </PanelAdaptable>
    </>
  )
}
