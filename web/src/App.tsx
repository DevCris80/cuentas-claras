import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router'

import { Toaster } from './componentes/ui/sonner'
import { Estructura } from './Estructura'
import { ProveedorDeTema } from './lib/tema'
import { Bolsillos } from './paginas/Bolsillos'
import { Categorias } from './paginas/Categorias'
import { Cuentas } from './paginas/Cuentas'
import { DetalleDeBolsillo } from './paginas/DetalleDeBolsillo'
import { DetalleDeCuenta } from './paginas/DetalleDeCuenta'
import { DetalleDeMeta } from './paginas/DetalleDeMeta'
import { Inicio } from './paginas/Inicio'
import { Login } from './paginas/Login'
import { Metas } from './paginas/Metas'
import { Movimientos } from './paginas/Movimientos'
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
                <Route path="cuentas/deudas" element={<Cuentas vista="deudas" />} />
                <Route path="cuentas/:cuentaId" element={<DetalleDeCuenta />} />
                <Route path="categorias" element={<Categorias />} />
                <Route path="movimientos" element={<Movimientos />} />
                <Route path="transferencias" element={<Transferencias />} />
                <Route path="reportes" element={<Reportes />} />
                <Route path="planear" element={<Navigate to="/planear/bolsillos" replace />} />
                <Route path="planear/metas" element={<Metas />} />
                <Route path="planear/metas/:metaId" element={<DetalleDeMeta />} />
                <Route path="planear/bolsillos" element={<Bolsillos />} />
                <Route path="planear/bolsillos/:bolsilloId" element={<DetalleDeBolsillo />} />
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
