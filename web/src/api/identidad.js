// Identidad de demostración del prototipo.
//
// La API del Entregable 2 autentica con cabeceras (X-Organizacion-Id,
// X-User-Id, X-Rol) para poder demostrar el flujo sin un proveedor de
// identidad. La SPA conserva esa identidad en localStorage y la envía en cada
// petición. Los valores por defecto coinciden con el seed reproducible.

const CLAVE = 'financia.identidad.v1'

export const IDENTIDAD_DEMO = {
  organizacionId: '11111111-1111-1111-1111-111111111111',
  usuarioId: '22222222-2222-2222-2222-222222222222',
  rol: 'tesorero',
}

const UUID = /^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$/

export function esUuid(valor) {
  return typeof valor === 'string' && UUID.test(valor.trim())
}

export function leerIdentidad() {
  try {
    const guardada = JSON.parse(localStorage.getItem(CLAVE) || 'null')
    if (guardada && esUuid(guardada.organizacionId) && esUuid(guardada.usuarioId)) {
      return { ...IDENTIDAD_DEMO, ...guardada }
    }
  } catch {
    // localStorage puede estar deshabilitado; se usa la identidad del seed.
  }
  return { ...IDENTIDAD_DEMO }
}

export function guardarIdentidad(identidad) {
  localStorage.setItem(CLAVE, JSON.stringify(identidad))
}

export function cabecerasIdentidad() {
  const identidad = leerIdentidad()
  return {
    'X-Organizacion-Id': identidad.organizacionId,
    'X-User-Id': identidad.usuarioId,
    'X-Rol': identidad.rol || 'tesorero',
  }
}
