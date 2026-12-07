// Cliente HTTP de FinancIA: Problem Details y cabeceras de identidad.

import { cabecerasIdentidad } from './identidad'

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? '/api/v1'

export class ProblemaApi extends Error {
  constructor(problema, status) {
    super(problema?.detail || `Error HTTP ${status}`)
    this.name = 'ProblemaApi'
    this.status = status
    this.codigo = problema?.codigo ?? 'ERROR_DESCONOCIDO'
    this.titulo = problema?.title ?? 'Error'
    this.detail = problema?.detail ?? `Error HTTP ${status}`
    this.requestId = problema?.request_id ?? null
    this.traceId = problema?.trace_id ?? null
    this.errores = problema?.errors ?? []
    this.problema = problema ?? null
  }
}

async function leerProblema(respuesta) {
  const tipo = respuesta.headers.get('content-type') || ''
  if (tipo.includes('json')) {
    try {
      return await respuesta.json()
    } catch {
      return null
    }
  }
  return null
}

export async function solicitar(ruta, opciones = {}) {
  const { method = 'GET', json, formData, headers = {}, senal } = opciones
  const cabeceras = { ...cabecerasIdentidad(), ...headers }
  const peticion = { method, headers: cabeceras, signal: senal }

  if (json !== undefined) {
    cabeceras['Content-Type'] = 'application/json'
    peticion.body = JSON.stringify(json)
  } else if (formData !== undefined) {
    // El navegador pone el boundary de multipart; no se fija Content-Type.
    peticion.body = formData
  }

  const respuesta = await fetch(`${API_BASE_URL}${ruta}`, peticion)
  if (!respuesta.ok) {
    throw new ProblemaApi(await leerProblema(respuesta), respuesta.status)
  }
  if (respuesta.status === 204) return null
  const tipo = respuesta.headers.get('content-type') || ''
  if (tipo.includes('json')) return respuesta.json()
  return respuesta
}

export async function descargarPdf(informeId) {
  const respuesta = await fetch(`${API_BASE_URL}/informes/${informeId}/pdf`, {
    headers: cabecerasIdentidad(),
  })
  if (!respuesta.ok) {
    throw new ProblemaApi(await leerProblema(respuesta), respuesta.status)
  }
  return respuesta.blob()
}

export { API_BASE_URL }
