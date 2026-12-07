export default function Cargando({ mensaje = 'Cargando información…' }) {
  return (
    <div className="estado-carga" role="status" aria-live="polite">
      <span className="girador" aria-hidden="true" />
      {mensaje}
    </div>
  )
}
