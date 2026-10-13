import type { Session } from '@supabase/supabase-js'
import { createContext, type ReactNode, use, useEffect, useState } from 'react'

import { supabase } from './lib/supabase'

/** `undefined` mientras se recupera la sesión guardada; `null` si no hay sesión. */
type EstadoDeSesion = Session | null | undefined

const ContextoDeSesion = createContext<EstadoDeSesion>(undefined)

export function ProveedorDeSesion({ children }: { children: ReactNode }) {
  const [sesion, setSesion] = useState<EstadoDeSesion>(undefined)

  useEffect(() => {
    // Emite INITIAL_SESSION al suscribirse, y luego cada login, logout y refresco.
    const { data } = supabase.auth.onAuthStateChange((_evento, nueva) => setSesion(nueva))
    return () => data.subscription.unsubscribe()
  }, [])

  return <ContextoDeSesion value={sesion}>{children}</ContextoDeSesion>
}

// oxlint-disable-next-line react/only-export-components
export function useSesion(): EstadoDeSesion {
  return use(ContextoDeSesion)
}
