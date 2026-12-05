import { useQuery } from '@tanstack/react-query'
import { Link } from 'react-router'

import { api, pedir } from '@/lib/api'
import { useEsPantallaAncha } from '@/lib/pantalla'
import { RegistroRapido } from '../paginas/Movimientos'
import { Alert, AlertDescription } from './ui/alert'
import { Dialog, DialogContent, DialogHeader, DialogTitle } from './ui/dialog'
import { Drawer, DrawerContent, DrawerHeader, DrawerTitle } from './ui/drawer'

const TITULO = 'Registrar movimiento'

/**
 * Registro rápido de un Movimiento desde cualquier pantalla: un drawer táctil en el
 * celular y un `Dialog` en PC. Se cierra solo al guardar.
 */
export function RegistroDeMovimiento(props: {
  abierto: boolean
  onCambiarAbierto: (abierto: boolean) => void
}) {
  const ancha = useEsPantallaAncha()
  const contenido = <ContenidoDelRegistro onRegistrado={() => props.onCambiarAbierto(false)} />

  if (ancha) {
    return (
      <Dialog open={props.abierto} onOpenChange={props.onCambiarAbierto}>
        <DialogContent aria-describedby={undefined} className="max-h-[90dvh] overflow-y-auto">
          <DialogHeader>
            <DialogTitle>{TITULO}</DialogTitle>
          </DialogHeader>
          {contenido}
        </DialogContent>
      </Dialog>
    )
  }

  return (
    <Drawer open={props.abierto} onOpenChange={props.onCambiarAbierto}>
      <DrawerContent aria-describedby={undefined}>
        <DrawerHeader>
          <DrawerTitle>{TITULO}</DrawerTitle>
        </DrawerHeader>
        <div className="overflow-y-auto px-6 pb-[calc(env(safe-area-inset-bottom)+1.5rem)]">
          {contenido}
        </div>
      </DrawerContent>
    </Drawer>
  )
}

function ContenidoDelRegistro({ onRegistrado }: { onRegistrado: () => void }) {
  // Las mismas claves que la pantalla de Movimientos: comparten caché.
  const cuentas = useQuery({ queryKey: ['cuentas'], queryFn: () => pedir(api.GET('/cuentas')) })
  const categorias = useQuery({
    queryKey: ['categorias'],
    queryFn: () => pedir(api.GET('/categorias')),
  })
  const error = cuentas.error ?? categorias.error

  if (error) {
    return (
      <Alert variant="destructivo">
        <AlertDescription>{error.message}</AlertDescription>
      </Alert>
    )
  }
  if (!(cuentas.data && categorias.data)) return <p className="text-secundario">Cargando…</p>
  if (cuentas.data.length === 0) {
    return (
      <p className="text-secundario">
        Para registrar un movimiento primero necesitas una cuenta.{' '}
        <Link className="font-medium text-acento-texto underline" to="/cuentas">
          Crea tu primera cuenta
        </Link>
        .
      </p>
    )
  }
  return (
    <RegistroRapido
      cuentas={cuentas.data}
      categorias={categorias.data}
      onRegistrado={onRegistrado}
    />
  )
}
