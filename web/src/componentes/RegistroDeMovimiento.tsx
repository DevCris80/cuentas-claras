import { Link } from 'react-router'

import { useCategorias, useCuentas } from '@/lib/consultas'
import { esCuentaDeDinero } from '@/lib/deudas'
import { Cargando } from './Cargando'
import { EstadoVacio } from './EstadoVacio'
import { type Prellenado, RegistroRapido } from './FormularioDeMovimiento'
import { PanelAdaptable } from './PanelAdaptable'
import { Alert, AlertDescription } from './ui/alert'
import { Button } from './ui/button'

/**
 * Registro rápido de un Movimiento desde cualquier pantalla: un drawer táctil en el
 * celular (a pantalla completa si es táctil) y un `Dialog` en PC. Se cierra solo al guardar o
 * al seguir un enlace.
 */
export function RegistroDeMovimiento(props: {
  abierto: boolean
  onCambiarAbierto: (abierto: boolean) => void
  /** Un gasto ya empezado. */
  prellenado?: Prellenado
}) {
  return (
    <PanelAdaptable
      abierto={props.abierto}
      onCambiarAbierto={props.onCambiarAbierto}
      titulo="Registrar movimiento"
      pantallaCompletaEnTactil
    >
      <ContenidoDelRegistro
        prellenado={props.prellenado}
        onRegistrado={() => props.onCambiarAbierto(false)}
      />
    </PanelAdaptable>
  )
}

function ContenidoDelRegistro({
  prellenado,
  onRegistrado,
}: {
  prellenado?: Prellenado
  onRegistrado: () => void
}) {
  const cuentas = useCuentas()
  const categorias = useCategorias()
  const error = cuentas.error ?? categorias.error

  if (error) {
    return (
      <Alert variant="destructivo">
        <AlertDescription>{error.message}</AlertDescription>
      </Alert>
    )
  }
  if (!(cuentas.data && categorias.data)) return <Cargando forma="formulario" />
  // Un Movimiento solo se registra en cuentas de dinero; la cuota de manejo (prellenada)
  // conserva su tarjeta, que no lo es.
  const cuentasVisibles = prellenado ? cuentas.data : cuentas.data.filter(esCuentaDeDinero)
  if (cuentasVisibles.length === 0) {
    return (
      <EstadoVacio
        accion={
          <Button asChild>
            <Link to="/cuentas">Crear mi primera cuenta</Link>
          </Button>
        }
      >
        Para registrar un movimiento primero necesitas una cuenta.
      </EstadoVacio>
    )
  }
  return (
    <RegistroRapido
      cuentas={cuentasVisibles}
      categorias={categorias.data}
      prellenado={prellenado}
      onRegistrado={onRegistrado}
    />
  )
}
