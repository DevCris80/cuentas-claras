import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { Link } from 'react-router'
import { toast } from 'sonner'

import { AvanceDeMeta } from '../componentes/AvanceDeMeta'
import { Cargando } from '../componentes/Cargando'
import { EstadoVacio } from '../componentes/EstadoVacio'
import { FormularioDeMeta, type ValoresDeMeta } from '../componentes/FormularioDeMeta'
import { NavegacionDePlanear } from '../componentes/NavegacionDePlanear'
import { PuntoDeColor } from '../componentes/Paleta'
import { PanelAdaptable } from '../componentes/PanelAdaptable'
import { Alert, AlertDescription } from '../componentes/ui/alert'
import { Button } from '../componentes/ui/button'
import { Card } from '../componentes/ui/card'
import { api, pedir } from '../lib/api'
import { CLAVES } from '../lib/consultas'
import { colorLibre } from '../lib/paleta'

export function Metas() {
  const consultas = useQueryClient()
  const [creando, setCreando] = useState(false)
  const metas = useQuery({
    queryKey: CLAVES.metas,
    queryFn: () => pedir(api.GET('/metas')),
  })

  const crear = useMutation({
    mutationFn: (valores: ValoresDeMeta) => pedir(api.POST('/metas', { body: valores })),
    onSuccess: async () => {
      toast.success('Ahorro creado.')
      await consultas.invalidateQueries({ queryKey: CLAVES.metas })
      setCreando(false)
    },
    onError: (error) => toast.error(error.message),
  })

  return (
    <section className="space-y-5">
      <NavegacionDePlanear />

      <div className="flex items-center justify-between gap-3">
        <h1 className="text-xl font-semibold">Ahorros</h1>
        {!!metas.data?.length && (
          <Button size="sm" className="shrink-0" onClick={() => setCreando(true)}>
            Nueva
          </Button>
        )}
      </div>

      {metas.isPending && <Cargando forma="lista" />}
      {metas.isError && (
        <Alert variant="destructivo">
          <AlertDescription>{metas.error.message}</AlertDescription>
        </Alert>
      )}
      {metas.data?.length === 0 && (
        <EstadoVacio accion={<Button onClick={() => setCreando(true)}>Crear ahorro</Button>}>
          Aún no tienes ahorros. Pueden tener una meta o solo llevar la cuenta.
        </EstadoVacio>
      )}
      {metas.data && metas.data.length > 0 && (
        <Card className="overflow-hidden p-0">
          <ul className="divide-y divide-borde">
            {metas.data.map((meta) => (
              <li key={meta.id}>
                <Link
                  to={`/planear/metas/${meta.id}`}
                  className="block space-y-2 px-4 py-3 transition-colors outline-none hover:bg-hover/50 focus-visible:bg-hover focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-acento/50"
                >
                  <div className="flex items-center gap-2">
                    <PuntoDeColor color={meta.color} className="size-3" />
                    <span className="min-w-0 flex-1 break-words font-medium">{meta.nombre}</span>
                  </div>
                  <AvanceDeMeta meta={meta} />
                </Link>
              </li>
            ))}
          </ul>
        </Card>
      )}

      <PanelAdaptable
        abierto={creando}
        onCambiarAbierto={setCreando}
        ocupado={crear.isPending}
        titulo="Nuevo ahorro"
      >
        {creando && (
          <FormularioDeMeta
            inicial={{
              nombre: '',
              monto_objetivo: '',
              fecha_objetivo: '',
              ahorrado: '',
              color: colorLibre(metas.data?.map((m) => m.color) ?? []),
            }}
            textoDeGuardar="Crear ahorro"
            enviando={crear.isPending}
            onGuardar={crear.mutate}
            onCancelar={() => setCreando(false)}
          />
        )}
      </PanelAdaptable>
    </section>
  )
}
