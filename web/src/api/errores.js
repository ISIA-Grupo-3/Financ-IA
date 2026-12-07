import { formatearDinero } from './formato'

// Traducción de los códigos estables de Problem Details (RFC 9457) a español.
const MENSAJES = {
  SOBRE_EJECUCION: 'El gasto dejaría el saldo del rubro por debajo de cero.',
  FUERA_DE_VIGENCIA: 'La fecha del soporte está fuera de la vigencia del convenio.',
  LIMITE_ADMINISTRATIVO: 'El gasto administrativo supera el porcentaje pactado.',
  SOPORTE_INVALIDO: 'El soporte debe ser PDF, JPG o PNG y no superar 10 MB.',
  GASTO_CONFIRMADO_INMUTABLE:
    'Un gasto confirmado no se edita; solo se anula con un motivo.',
  SOLICITUD_INVALIDA: 'La solicitud no es válida. Revisa los campos.',
  RECURSO_DUPLICADO: 'Ya existe un registro con esos datos.',
  NO_ENCONTRADO: 'No se encontró el recurso solicitado.',
  NO_AUTENTICADO: 'La identidad de demostración no es válida.',
  SIN_PERMISO: 'La identidad no tiene permisos para esta operación.',
  CONFLICTO_CONCURRENCIA:
    'Otro usuario modificó el convenio; reintenta la confirmación.',
  LLM_NO_DISPONIBLE:
    'El servicio de IA no está disponible; puedes registrar el gasto manualmente.',
  DEPENDENCIA_NO_DISPONIBLE:
    'Una dependencia no está disponible; intenta de nuevo más tarde.',
  ERROR_INTERNO: 'Ocurrió un error interno al procesar la solicitud.',
}

export function codigoDeError(error) {
  if (!error) return null
  return error.codigo || error.problema?.codigo || 'ERROR_DESCONOCIDO'
}

export function mensajeDeError(error, saldoDisponible) {
  if (!error) return ''
  const codigo = codigoDeError(error)
  let mensaje =
    MENSAJES[codigo] ||
    error.detail ||
    error.problema?.detail ||
    error.message ||
    'Ocurrió un error inesperado.'
  if (codigo === 'SOBRE_EJECUCION' && saldoDisponible !== undefined && saldoDisponible !== null) {
    mensaje += ` Saldo disponible: ${formatearDinero(saldoDisponible)}.`
  }
  return mensaje
}

export function detalleTecnico(error) {
  if (!error) return null
  const requestId = error.requestId || error.problema?.request_id
  const traceId = error.traceId || error.problema?.trace_id
  if (!requestId && !traceId) return null
  return { requestId, traceId }
}
