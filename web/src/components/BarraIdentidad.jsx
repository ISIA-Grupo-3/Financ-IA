import { useState } from 'react'
import { useQueryClient } from '@tanstack/react-query'
import { esUuid, guardarIdentidad, leerIdentidad } from '../api/identidad'

export default function BarraIdentidad() {
  const queryClient = useQueryClient()
  const [abierta, setAbierta] = useState(false)
  const [identidad, setIdentidad] = useState(leerIdentidad)
  const [mensaje, setMensaje] = useState('')

  function actualizar(campo, valor) {
    setIdentidad((actual) => ({ ...actual, [campo]: valor }))
    setMensaje('')
  }

  function aplicar(evento) {
    evento.preventDefault()
    if (!esUuid(identidad.organizacionId) || !esUuid(identidad.usuarioId)) {
      setMensaje('Organización y usuario deben ser UUID válidos.')
      return
    }
    guardarIdentidad(identidad)
    setMensaje('Identidad aplicada.')
    queryClient.invalidateQueries()
  }

  return (
    <div className="identidad">
      <button
        type="button"
        className="boton-secundario"
        onClick={() => setAbierta((valor) => !valor)}
        aria-expanded={abierta}
      >
        Identidad de demostración
      </button>
      {abierta ? (
        <form className="identidad-form" onSubmit={aplicar}>
          <label>
            Organización (UUID)
            <input
              value={identidad.organizacionId}
              onChange={(evento) => actualizar('organizacionId', evento.target.value)}
              spellCheck="false"
            />
          </label>
          <label>
            Usuario (UUID)
            <input
              value={identidad.usuarioId}
              onChange={(evento) => actualizar('usuarioId', evento.target.value)}
              spellCheck="false"
            />
          </label>
          <label>
            Rol
            <select
              value={identidad.rol}
              onChange={(evento) => actualizar('rol', evento.target.value)}
            >
              <option value="tesorero">Tesorero</option>
              <option value="director">Director</option>
              <option value="admin">Administrador</option>
            </select>
          </label>
          <button type="submit">Aplicar identidad</button>
          {mensaje ? <p className="nota-identidad">{mensaje}</p> : null}
        </form>
      ) : null}
    </div>
  )
}
