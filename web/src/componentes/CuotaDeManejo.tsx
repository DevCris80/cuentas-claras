import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { toast } from 'sonner'

import type { components } from '@/api/schema'
import { api, pedir } from '@/lib/api'
import { CLAVES } from '@/lib/consultas'
import { formatearCOP, montoDesdeAPI } from '@/lib/dinero'
import { RegistroDeMovimiento } from './RegistroDeMovimiento'
import { Button } from './ui/button'

type Cuenta = components['schemas']['CuentaDeDeuda']

/** «¿Registrar cuota de manejo?»: registrarla como gasto u omitirla hasta el siguiente corte. */
export function CuotaDeManejo({ cuenta }: { cuenta: Cuenta }) {
  const [abierto, setAbierto] = useState(false)
  const consultas = useQueryClient()
  const { corte, cuota_de_manejo: cuota } = cuenta.deuda
  const atender = useMutation({
    mutationFn: () =>
      pedir(
        api.POST('/deudas/{cuenta_id}/cuota-de-manejo/atendida', {
          // El corte que se está mostrando, aunque entretanto haya llegado otro.
          params: { path: { cuenta_id: cuenta.id }, query: { corte: corte?.fecha } },
        }),
      ),
    onSuccess: () => consultas.invalidateQueries({ queryKey: CLAVES.cuentas }),
    onError: (error) => toast.error(error.message),
  })

  if (!corte?.cuota_de_manejo_pendiente || cuota == null) return null

  return (
    <div className="space-y-2">
      <p className="font-medium break-words">
        ¿Registrar cuota de manejo de {formatearCOP(cuota)}?
      </p>
      <div className="flex gap-2">
        <Button size="sm" onClick={() => setAbierto(true)} disabled={atender.isPending}>
          Registrar
        </Button>
        <Button
          size="sm"
          variant="secondary"
          onClick={() => atender.mutate()}
          disabled={atender.isPending}
        >
          Omitir
        </Button>
      </div>
      <RegistroDeMovimiento
        abierto={abierto}
        onCambiarAbierto={setAbierto}
        prellenado={{
          cuenta_id: cuenta.id,
          monto: montoDesdeAPI(cuota),
          descripcion: 'Cuota de manejo',
          cuota_de_manejo_del_corte: corte.fecha,
        }}
      />
    </div>
  )
}
