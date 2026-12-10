import { Calendar, CircleAlert, CircleCheck } from 'lucide-react'

import type { components } from '../api/schema'
import { formatearCOP } from '../lib/dinero'
import { formatearFecha, hoy } from '../lib/fechas'
import { abonoMensualSugerido, estadoDeMeta } from '../lib/metas'
import { tonoDe } from '../lib/paleta'

/** Avance de una `MetaDeAhorro`: montos, barra en su color, porcentaje y estado. */
export function AvanceDeMeta({ meta }: { meta: components['schemas']['MetaLeida'] }) {
  const fechaHoy = hoy()
  const estado = estadoDeMeta(meta, fechaHoy)
  const mensual = abonoMensualSugerido(meta, fechaHoy)
  const ancho = Math.min(Math.max(meta.porcentaje, 0), 100)

  return (
    <div className="space-y-1.5">
      <div className="flex items-baseline justify-between gap-2 text-sm text-secundario tabular-nums">
        <span>
          {formatearCOP(meta.avance)} de {formatearCOP(meta.monto_objetivo)}
        </span>
        <span className="shrink-0 font-medium">{meta.porcentaje} %</span>
      </div>
      {/* La barra repite lo que ya dice el texto: se oculta a los lectores de pantalla. */}
      <div aria-hidden="true" className="h-2 overflow-hidden rounded-full bg-hover">
        <div
          className="h-full rounded-full"
          style={{ width: `${ancho}%`, backgroundColor: tonoDe(meta.color) }}
        />
      </div>
      {estado === 'cumplida' && (
        <p className="flex items-center gap-1.5 text-sm font-medium text-ingreso">
          <CircleCheck className="size-4 shrink-0" aria-hidden="true" />
          Cumplida
        </p>
      )}
      {estado === 'vencida' && meta.fecha_objetivo && (
        <p className="flex items-center gap-1.5 text-sm font-medium text-gasto">
          <CircleAlert className="size-4 shrink-0" aria-hidden="true" />
          Venció el {formatearFecha(meta.fecha_objetivo)}
        </p>
      )}
      {estado === 'en_curso' && meta.fecha_objetivo && mensual && (
        <p className="flex items-center gap-1.5 text-sm text-secundario">
          <Calendar className="size-4 shrink-0" aria-hidden="true" />
          Abona {formatearCOP(mensual)} al mes para llegar el {formatearFecha(meta.fecha_objetivo)}
        </p>
      )}
    </div>
  )
}
