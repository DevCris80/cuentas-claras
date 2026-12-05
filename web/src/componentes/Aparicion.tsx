import { type ReactNode, useEffect, useState } from 'react'

import { crearRegistroDeVisitas } from '@/lib/aparicion'

/** Las pantallas ya vistas en esta sesión (se olvida al recargar). */
const visitas = crearRegistroDeVisitas()

/**
 * Envuelve una pantalla para que aparezca con la animación suave la primera vez que se
 * abre. Anima la pantalla entera, nunca fila por fila. `pantalla` sale de `pantallaDe`.
 */
export function Aparicion({ pantalla, children }: { pantalla: string; children: ReactNode }) {
  // Se decide al montar: lo que pase después en la pantalla no vuelve a animarla.
  const [animar] = useState(() => visitas.esPrimera(pantalla))
  useEffect(() => visitas.marcar(pantalla), [pantalla])

  return (
    <div className={animar ? 'relative animate-aparecer motion-reduce:animate-none' : undefined}>
      {children}
    </div>
  )
}
