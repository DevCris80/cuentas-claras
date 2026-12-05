import { Toaster as Sonner, type ToasterProps } from 'sonner'

import { useTema } from '@/lib/tema'

function Toaster(props: ToasterProps) {
  const { tema } = useTema()
  const temaDeSonner = tema === 'claro' ? 'light' : tema === 'oscuro' ? 'dark' : 'system'

  return (
    <Sonner
      theme={temaDeSonner}
      position="top-center"
      closeButton
      toastOptions={{
        classNames: {
          toast: 'rounded-2xl border-borde shadow-suave',
          title: 'text-texto',
          description: 'text-secundario',
          actionButton: 'bg-acento text-sobre-acento rounded-full',
          cancelButton: 'bg-tarjeta-elevada text-texto rounded-full',
        },
      }}
      {...props}
    />
  )
}

export { Toaster }
