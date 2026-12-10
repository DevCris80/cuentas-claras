import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router'

import { Toaster } from './componentes/ui/sonner'
import { Estructura } from './Estructura'
import { ProveedorDeTema } from './lib/tema'
import { Categorias } from './paginas/Categorias'
import { Cuentas } from './paginas/Cuentas'
import { DetalleDeCuenta } from './paginas/DetalleDeCuenta'
import { Inicio } from './paginas/Inicio'
import { Login } from './paginas/Login'
import { Movimientos } from './paginas/Movimientos'
import { Presupuestos } from './paginas/Presupuestos'
import { Reportes } from './paginas/Reportes'
import { Transferencias } from './paginas/Transferencias'
import { ProveedorDeSesion } from './sesion'

const consultas = new QueryClient({
  defaultOptions: { queries: { retry: false, refetchOnWindowFocus: false } },
})

export function App() {
  return (
    <QueryClientProvider client={consultas}>
      <ProveedorDeTema>
        <ProveedorDeSesion>
          <BrowserRouter>
            <Routes>
              <Route path="/login" element={<Login />} />
              <Route element={<Estructura />}>
                <Route index element={<Inicio />} />
                <Route path="cuentas" element={<Cuentas />} />
                <Route path="cuentas/:cuentaId" element={<DetalleDeCuenta />} />
                <Route path="categorias" element={<Categorias />} />
                <Route path="movimientos" element={<Movimientos />} />
                <Route path="transferencias" element={<Transferencias />} />
                <Route path="reportes" element={<Reportes />} />
                <Route path="planear" element={<Presupuestos />} />
              </Route>
              <Route path="*" element={<Navigate to="/" replace />} />
            </Routes>
          </BrowserRouter>
          <Toaster />
        </ProveedorDeSesion>
      </ProveedorDeTema>
    </QueryClientProvider>
  )
}
