import { NavLink } from 'react-router-dom'
import BarraIdentidad from './BarraIdentidad'

export default function Layout({ children }) {
  return (
    <div className="aplicacion">
      <header className="cabecera">
        <div className="marca">
          <span className="marca-icono" aria-hidden="true">
            F
          </span>
          <div>
            <p className="marca-nombre">FinancIA</p>
            <p className="marca-lema">Trazabilidad de fondos para ESAL</p>
          </div>
        </div>
        <nav className="navegacion" aria-label="Navegación principal">
          <NavLink to="/convenios" className={({ isActive }) => (isActive ? 'activo' : '')}>
            Convenios
          </NavLink>
          <NavLink to="/normativa" className={({ isActive }) => (isActive ? 'activo' : '')}>
            Asistente normativo
          </NavLink>
        </nav>
        <BarraIdentidad />
      </header>
      <main className="contenido">{children}</main>
      <footer className="pie">
        <p>
          Prototipo ISIA 2026-II, Grupo 3. La IA solo propone; la confirmación es
          humana.
        </p>
      </footer>
    </div>
  )
}
