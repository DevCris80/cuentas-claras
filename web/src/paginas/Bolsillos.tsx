import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { Link } from 'react-router'
import { toast } from 'sonner'

import { AvanceDeBolsillo } from '../componentes/AvanceDeBolsillo'
import { Cargando } from '../componentes/Cargando'
import { EstadoVacio } from '../componentes/EstadoVacio'
import { type CamposDeBolsillo, FormularioDeBolsillo } from '../componentes/FormularioDeBolsillo'
import { NavegacionDePlanear } from '../componentes/NavegacionDePlanear'
import { PuntoDeColor } from '../componentes/Paleta'
import { PanelAdaptable } from '../componentes/PanelAdaptable'
import { RecargaDeBolsillo } from '../componentes/RecargaDeBolsillo'
import { Alert, AlertDescription } from '../componentes/ui/alert'
import { Button } from '../componentes/ui/button'
import { Card } from '../componentes/ui/card'
import { api, pedir } from '../lib/api'
import { CLAVES, useCategorias } from '../lib/consultas'
import { montoParaAPI } from '../lib/dinero'
import { hoy } from '../lib/fechas'
import { colorLibre } from '../lib/paleta'

export function Bolsillos() {
  const consultas = useQueryClient()
  const [creando, setCreando] = useState(false)
  const categorias = useCategorias()
  const bolsillos = useQuery({
    queryKey: CLAVES.bolsillos,
    queryFn: () => pedir(api.GET('/bolsillos')),
  })
  const error = bolsillos.error ?? categorias.error
  const deGasto = categorias.data?.filter((c) => c.tipo === 'gasto') ?? []

  const crear = useMutation({
    mutationFn: ({ recarga_inicial, ...valores }: CamposDeBolsillo) => {
      const monto = montoParaAPI(recarga_inicial)
      return pedir(
        api.POST('/bolsillos', {
          body: {
            ...valores,
            recarga_inicial: Number(monto) > 0 ? monto : null,
          },
        }),
      )
    },
    onSuccess: async () => {
      toast.success('Bolsillo creado.')
      await consultas.invalidateQueries({ queryKey: CLAVES.bolsillos })
      setCreando(false)
    },
    onError: (error) => toast.error(error.message),
  })

  return (
    <section className="space-y-5">
      <NavegacionDePlanear />

      <div className="flex items-center justify-between gap-3">
        <h1 className="text-xl font-semibold">Bolsillos</h1>
        {!!bolsillos.data?.length && deGasto.length > 0 && (
          <Button size="sm" className="shrink-0" onClick={() => setCreando(true)}>
            Nuevo
          </Button>
        )}
      </div>

      {error ? (
        <Alert variant="destructivo">
          <AlertDescription>{error.message}</AlertDescription>
        </Alert>
      ) : !bolsillos.data || !categorias.data ? (
        <Cargando forma="lista" />
      ) : bolsillos.data.length === 0 ? (
        <EstadoVacio
          accion={
            deGasto.length > 0 ? (
              <Button onClick={() => setCreando(true)}>Crear bolsillo</Button>
            ) : (
              <Button asChild>
                <Link to="/categorias">Crear una categoría de gasto</Link>
              </Button>
            )
          }
        >
          Aún no tienes bolsillos.
        </EstadoVacio>
      ) : (
        <Card className="overflow-hidden p-0">
          <ul className="divide-y divide-borde">
            {bolsillos.data.map((bolsillo) => (
              <li key={bolsillo.id}>
                <Link
                  to={`/planear/bolsillos/${bolsillo.id}`}
                  className="block space-y-2 px-4 pt-3 pb-2 transition-colors outline-none hover:bg-hover/50 focus-visible:bg-hover focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-acento/50"
                >
                  <div className="flex items-center gap-2">
                    <PuntoDeColor color={bolsillo.color} className="size-3" />
                    <span className="min-w-0 flex-1 break-words font-medium">
                      {bolsillo.nombre}
                    </span>
                    <span className="min-w-0 truncate text-sm text-secundario">
                      {categorias.data.find((c) => c.id === bolsillo.categoria_id)?.nombre}
                    </span>
                  </div>
                  <AvanceDeBolsillo ciclo={bolsillo.ciclo} />
                </Link>
                <div className="flex justify-end px-4 pb-3">
                  <RecargaDeBolsillo bolsillo={bolsillo} />
                </div>
              </li>
            ))}
          </ul>
        </Card>
      )}

      <PanelAdaptable
        abierto={creando}
        onCambiarAbierto={setCreando}
        ocupado={crear.isPending}
        titulo="Nuevo bolsillo"
      >
        {creando && (
          <FormularioDeBolsillo
            inicial={{
              nombre: '',
              categoria_id: '',
              color: colorLibre(bolsillos.data?.map((b) => b.color) ?? []),
              cuenta_ids: [],
              recarga_inicial: '',
            fecha_inicio: hoy(),
            }}
            categorias={deGasto}
            textoDeGuardar="Crear bolsillo"
            enviando={crear.isPending}
            onGuardar={crear.mutate}
            onCancelar={() => setCreando(false)}
          />
        )}
      </PanelAdaptable>
    </section>
  )
}
