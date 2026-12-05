import { createContext, type ReactNode, use, useEffect, useState } from 'react'

/** El tema elegido por la persona. `sistema` sigue al dispositivo. */
export type Tema = 'claro' | 'oscuro' | 'sistema'

const CLAVE = 'cuentas-claras:tema'
const CONSULTA_DE_SISTEMA = '(prefers-color-scheme: dark)'

function leerTema(): Tema {
  try {
    const guardado = localStorage.getItem(CLAVE)
    return guardado === 'claro' || guardado === 'oscuro' ? guardado : 'sistema'
  } catch {
    return 'sistema'
  }
}

/** Aplica el tema al documento y actualiza el color de la barra del navegador. */
function aplicarTema(tema: Tema) {
  const oscuro =
    tema === 'oscuro' ||
    (tema === 'sistema' && window.matchMedia(CONSULTA_DE_SISTEMA).matches)
  const raiz = document.documentElement
  raiz.classList.toggle('dark', oscuro)
  raiz.style.colorScheme = oscuro ? 'dark' : 'light'

  const fondo = getComputedStyle(raiz).getPropertyValue('--fondo').trim()
  if (fondo) {
    document.querySelector('meta[name="theme-color"]')?.setAttribute('content', fondo)
  }
}

interface ValorDelTema {
  tema: Tema
  cambiarTema: (tema: Tema) => void
}

const ContextoDelTema = createContext<ValorDelTema | null>(null)

export function ProveedorDeTema({ children }: { children: ReactNode }) {
  const [tema, setTema] = useState<Tema>(leerTema)

  useEffect(() => {
    aplicarTema(tema)
    if (tema !== 'sistema') return

    // Mientras siga al dispositivo, reacciona a sus cambios en vivo.
    const consulta = window.matchMedia(CONSULTA_DE_SISTEMA)
    const alCambiar = () => aplicarTema('sistema')
    consulta.addEventListener('change', alCambiar)
    return () => consulta.removeEventListener('change', alCambiar)
  }, [tema])

  function cambiarTema(nuevo: Tema) {
    setTema(nuevo)
    try {
      if (nuevo === 'sistema') localStorage.removeItem(CLAVE)
      else localStorage.setItem(CLAVE, nuevo)
    } catch {
      // Sin almacenamiento el tema cambia igual, solo no se recuerda.
    }
  }

  return <ContextoDelTema value={{ tema, cambiarTema }}>{children}</ContextoDelTema>
}

// oxlint-disable-next-line react/only-export-components
export function useTema(): ValorDelTema {
  const valor = use(ContextoDelTema)
  if (!valor) throw new Error('useTema necesita un ProveedorDeTema')
  return valor
}
