import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import {
  BrowserRouter,
  Link,
  Navigate,
  Route,
  Routes,
} from 'react-router-dom'
import Layout from './components/Layout'
import ListaConvenios from './features/convenios/ListaConvenios'
import DetalleConvenio from './features/convenios/DetalleConvenio'
import CargarSoporte from './features/gastos/CargarSoporte'
import AsistenteNormativo from './features/normativa/AsistenteNormativo'

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      retry: 1,
      staleTime: 15_000,
      refetchOnWindowFocus: false,
    },
  },
})

function NoEncontrada() {
  return (
    <section className="pagina">
      <h1>Pantalla no encontrada</h1>
      <p>La ruta solicitada no existe en el prototipo.</p>
      <Link className="boton" to="/convenios">
        Ir a convenios
      </Link>
    </section>
  )
}

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <Layout>
          <Routes>
            <Route path="/" element={<Navigate to="/convenios" replace />} />
            <Route path="/convenios" element={<ListaConvenios />} />
            <Route path="/convenios/:convenioId" element={<DetalleConvenio />} />
            <Route
              path="/convenios/:convenioId/soportes/nuevo"
              element={<CargarSoporte />}
            />
            <Route path="/normativa" element={<AsistenteNormativo />} />
            <Route path="*" element={<NoEncontrada />} />
          </Routes>
        </Layout>
      </BrowserRouter>
    </QueryClientProvider>
  )
}
