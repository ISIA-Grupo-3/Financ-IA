// Formatos deterministas para la SPA (sin depender de ICU del navegador).

export function formatearDinero(valor) {
  if (valor === undefined || valor === null || valor === '') return '—'
  const texto = String(valor).trim()
  if (!texto) return '—'
  const negativo = texto.startsWith('-')
  const limpio = negativo ? texto.slice(1) : texto
  const [entero = '0', decimales = '00'] = limpio.split('.')
  const grupos = entero.replace(/\B(?=(\d{3})+(?!\d))/g, '.')
  const centavos = decimales.padEnd(2, '0').slice(0, 2)
  return `${negativo ? '-' : ''}$ ${grupos},${centavos}`
}

export function numeroDesdeDinero(valor) {
  const numero = Number.parseFloat(String(valor ?? ''))
  return Number.isFinite(numero) ? numero : 0
}

export function formatearFecha(valor) {
  if (!valor) return '—'
  const [anio, mes, dia] = String(valor).slice(0, 10).split('-')
  if (!anio || !mes || !dia) return String(valor)
  return `${dia}/${mes}/${anio}`
}

export function formatearPorcentaje(valor) {
  const numero = Number(valor)
  if (!Number.isFinite(numero)) return '—'
  return `${(numero * 100).toFixed(2).replace('.', ',')} %`
}

export function formatearConfianza(valor) {
  const numero = Number(valor)
  if (!Number.isFinite(numero)) return '—'
  return `${(numero * 100).toFixed(0)} %`
}

export function porcentajeEjecutado(ejecutado, tope) {
  const denominador = numeroDesdeDinero(tope)
  if (denominador <= 0) return 0
  return Math.min(100, Math.max(0, (numeroDesdeDinero(ejecutado) / denominador) * 100))
}

export function hoyIso() {
  const ahora = new Date()
  const mes = String(ahora.getMonth() + 1).padStart(2, '0')
  const dia = String(ahora.getDate()).padStart(2, '0')
  return `${ahora.getFullYear()}-${mes}-${dia}`
}
