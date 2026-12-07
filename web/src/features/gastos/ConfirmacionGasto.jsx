import { codigoDeError, mensajeDeError } from '../../api/errores'
import {
  formatearConfianza,
  formatearDinero,
} from '../../api/formato'

function formatearValor(valor) {
  if (Array.isArray(valor)) return valor.map(formatearValor).join(', ')
  if (valor && typeof valor === 'object') {
    return Object.entries(valor)
      .map(([clave, contenido]) => `${clave}: ${formatearValor(contenido)}`)
      .join('; ')
  }
  return String(valor ?? '—')
}

function valorCampo(campo) {
  return formatearValor(campo.valor)
}

export default function ConfirmacionGasto({
  propuesta,
  rubro,
  saldoResultante,
  saldoDisponible,
  error,
  confirmando = false,
  deshabilitado = false,
  onConfirmar,
}) {
  const codigo = propuesta?.rubroCodigo || rubro?.codigo
  const nombre = propuesta?.rubroNombre || rubro?.nombre
  const saldo = saldoResultante ?? propuesta?.saldoResultante
  const mensaje = error ? mensajeDeError(error, saldoDisponible) : ''
  const codigoError = error ? codigoDeError(error) : null
  const campos = propuesta?.campos ?? []
  const requiereRevision = campos.some((campo) => campo.requiereRevision)

  return (
    <section className="tarjeta confirmacion" aria-labelledby="confirmacion-titulo">
      <header className="confirmacion-cabecera">
        <div>
          <h2 id="confirmacion-titulo">Confirmación humana</h2>
          <p className="meta">
            La IA solo propone. Revisa la imputación y confirma tú.
          </p>
        </div>
        <span className="insignia insignia-pendiente">Pendiente de confirmar</span>
      </header>

      <dl className="datos-confirmacion">
        <div>
          <dt>Rubro a imputar</dt>
          <dd>{codigo && nombre ? `${codigo} · ${nombre}` : 'Selecciona un rubro'}</dd>
        </div>
        <div>
          <dt>Saldo resultante</dt>
          <dd className="destacado">{formatearDinero(saldo)}</dd>
        </div>
      </dl>

      {campos.length ? (
        <>
          <h3>Datos extraídos por la IA</h3>
          {requiereRevision ? (
            <p className="alerta alerta-aviso" role="status">
              Hay campos con confianza baja. Revísalos antes de confirmar.
            </p>
          ) : null}
          <div className="tabla-envoltura">
            <table className="tabla-compacta">
              <thead>
                <tr>
                  <th>Campo</th>
                  <th>Valor propuesto</th>
                  <th className="numerico">Confianza</th>
                  <th>Revisión</th>
                </tr>
              </thead>
              <tbody>
                {campos.map((campo) => (
                  <tr key={campo.campo}>
                    <td>{campo.campo}</td>
                    <td>{valorCampo(campo)}</td>
                    <td className="numerico">{formatearConfianza(campo.confianza)}</td>
                    <td>
                      {campo.requiereRevision ? (
                        <span className="insignia insignia-aviso">Revisar</span>
                      ) : (
                        <span className="insignia insignia-ok">OK</span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      ) : null}

      {error ? (
        <div className="alerta alerta-error" role="alert">
          <p className="alerta-mensaje">{mensaje}</p>
          {codigoError ? (
            <p className="codigo-error">Código: {codigoError}</p>
          ) : null}
        </div>
      ) : null}

      <div className="acciones">
        <button
          type="button"
          className="boton"
          onClick={onConfirmar}
          disabled={confirmando || deshabilitado}
        >
          {confirmando ? 'Confirmando…' : 'Confirmar gasto'}
        </button>
        <p className="nota">
          Esta acción descuenta el saldo del rubro y queda en la bitácora.
        </p>
      </div>
    </section>
  )
}
