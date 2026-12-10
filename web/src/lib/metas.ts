export type MetaConAvance = {
  /** `null` en un ahorro sin meta: siempre está en curso. */
  monto_objetivo: string | null
  avance: string
  fecha_objetivo?: string | null
}

export type EstadoDeMeta = 'en_curso' | 'cumplida' | 'vencida'

/** Centavos enteros de un monto decimal, para no arrastrar errores de coma flotante. */
const centavos = (monto: string) => Math.round(Number(monto) * 100)

/** Si el avance ya alcanzó el objetivo, la meta está cumplida aunque la fecha haya pasado. */
export function estadoDeMeta(meta: MetaConAvance, hoy: string): EstadoDeMeta {
  if (meta.monto_objetivo === null) return 'en_curso'
  if (centavos(meta.avance) >= centavos(meta.monto_objetivo)) return 'cumplida'
  const fecha = meta.fecha_objetivo
  if (fecha && fecha < hoy) return 'vencida'
  return 'en_curso'
}

/** Lo que falta repartido entre los meses que quedan, en pesos enteros y hacia arriba. */
export function abonoMensualSugerido(meta: MetaConAvance, hoy: string): string | null {
  const fecha = meta.fecha_objetivo
  if (!fecha || meta.monto_objetivo === null || estadoDeMeta(meta, hoy) !== 'en_curso') return null
  const meses = Math.max(
    1,
    (Number(fecha.slice(0, 4)) - Number(hoy.slice(0, 4))) * 12 +
      (Number(fecha.slice(5, 7)) - Number(hoy.slice(5, 7))),
  )
  const falta = centavos(meta.monto_objetivo) - centavos(meta.avance)
  return String(Math.ceil(falta / (meses * 100)))
}
