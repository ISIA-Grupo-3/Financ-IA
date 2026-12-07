import { codigoDeError, detalleTecnico, mensajeDeError } from '../api/errores'

export default function ErrorPanel({ error, saldoDisponible, mensaje }) {
  const texto = mensaje || mensajeDeError(error, saldoDisponible)
  const codigo = codigoDeError(error)
  const tecnico = detalleTecnico(error)
  return (
    <div className="alerta alerta-error" role="alert">
      <p className="alerta-mensaje">{texto}</p>
      {codigo ? <p className="codigo-error">Código: {codigo}</p> : null}
      {tecnico?.requestId ? (
        <p className="traza">request_id: {tecnico.requestId}</p>
      ) : null}
      {error?.errors?.length ? (
        <ul className="lista-errores">
          {error.errors.map((item) => (
            <li key={`${item.field}-${item.message}`}>
              <strong>{item.field}:</strong> {item.message}
            </li>
          ))}
        </ul>
      ) : null}
    </div>
  )
}
