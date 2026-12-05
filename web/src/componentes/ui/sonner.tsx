import { Toaster as Sonner, type ToasterProps } from 'sonner'

import { useTema } from '@/lib/tema'

/** Sus colores y formas salen de las reglas de Sonner en `index.css`. */
function Toaster(props: ToasterProps) {
  const { tema } = useTema()
  const temaDeSonner = tema === 'claro' ? 'light' : tema === 'oscuro' ? 'dark' : 'system'

  return (
    <Sonner
      theme={temaDeSonner}
      position="top-center"
      closeButton
      richColors
      {...props}
    />
  )
}

export { Toaster }
