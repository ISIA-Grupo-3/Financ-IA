import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { solicitar } from '../../api/client'
import { mensajeDeError } from '../../api/errores'
import {
  formatearConfianza,
  formatearDinero,
  formatearFecha,
  hoyIso,
  numeroDesdeDinero,
} from '../../api/formato'
import Cargando from '../../components/Cargando'
import ErrorPanel from '../../components/ErrorPanel'
import ConfirmacionGasto from './ConfirmacionGasto'

const TIPOS_SOPORTE = ['application/pdf', 'image/jpeg', 'image/png']
const MAXIMO_SOPORTE = 10485760

function problemaLocal(codigo, detail) {
  return { codigo, detail }
}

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

function PropuestaDetalle({ propuesta }) {
  if (!propuesta) return null
  return (
    <section className="tarjeta" aria-labelledby="propuesta-titulo">
      <header className="tarjeta-cabecera">
        <div>
          <h2 id="propuesta-titulo">Propuesta de la IA</h2>
          <p className="meta">
            {propuesta.modelo} · {propuesta.versionPrompt}
          </p>
        </div>
        <span className="insignia insignia-aviso">Sin confirmar</span>
      </header>
      <div className="tabla-envoltura">
        <table className="tabla-compacta">
          <thead>
            <tr>
              <th>Campo</th>
              <th>Valor</th>
              <th className="numerico">Confianza</th>
            </tr>
          </thead>
          <tbody>
            {propuesta.campos.map((campo) => (
              <tr key={campo.campo}>
                <td>{campo.campo}</td>
                <td>{valorCampo(campo)}</td>
                <td className="numerico">
                  {formatearConfianza(campo.confianza)}
                  {campo.requiereRevision ? (
                    <span className="insignia insignia-aviso">Revisar</span>
                  ) : null}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {propuesta.saldoResultante ? (
        <p className="meta">
          Saldo resultante de la propuesta:{' '}
          <strong>{formatearDinero(propuesta.saldoResultante)}</strong>
        </p>
      ) : null}
    </section>
  )
}

export default function CargarSoporte() {
  const { convenioId } = useParams()
  const queryClient = useQueryClient()
  const convenioQuery = useQuery({
    queryKey: ['convenio', convenioId],
    queryFn: () => solicitar(`/convenios/${convenioId}`),
  })

  const [formulario, setFormulario] = useState({
    valor: '',
    fechaSoporte: hoyIso(),
    proveedorNombre: '',
    proveedorNit: '',
    rubroId: '',
    esAdministrativo: false,
  })
  const [archivo, setArchivo] = useState(null)
  const [claveArchivo, setClaveArchivo] = useState(0)
  const [paso, setPaso] = useState('formulario')
  const [gasto, setGasto] = useState(null)
  const [propuesta, setPropuesta] = useState(null)
  const [aviso, setAviso] = useState('')
  const [errorCarga, setErrorCarga] = useState(null)
  const [errorConfirmacion, setErrorConfirmacion] = useState(null)
  const [saldoError, setSaldoError] = useState(null)
  const [confirmando, setConfirmando] = useState(false)
  const [confirmado, setConfirmado] = useState(null)

  const convenio = convenioQuery.data

  useEffect(() => {
    if (convenio && !formulario.rubroId) {
      setFormulario((actual) => ({
        ...actual,
        rubroId: convenio.rubros?.[0]?.id ?? '',
      }))
    }
  }, [convenio, formulario.rubroId])

  if (convenioQuery.isPending) return <Cargando mensaje="Cargando convenio…" />
  if (convenioQuery.isError) {
    return (
      <section className="pagina">
        <ErrorPanel error={convenioQuery.error} />
        <Link to="/convenios">Volver a convenios</Link>
      </section>
    )
  }

  const rubroSeleccionado =
    convenio.rubros.find((rubro) => rubro.id === formulario.rubroId) ?? null
  const saldoProyectado = rubroSeleccionado
    ? (
        numeroDesdeDinero(rubroSeleccionado.saldoDisponible) -
        numeroDesdeDinero(formulario.valor)
      ).toFixed(2)
    : null

  function cambiar(campo, valor) {
    setFormulario((actual) => ({ ...actual, [campo]: valor }))
    setErrorCarga(null)
  }

  function reiniciar() {
    setFormulario({
      valor: '',
      fechaSoporte: hoyIso(),
      proveedorNombre: '',
      proveedorNit: '',
      rubroId: convenio.rubros?.[0]?.id ?? '',
      esAdministrativo: false,
    })
    setArchivo(null)
    setClaveArchivo((valor) => valor + 1)
    setPaso('formulario')
    setGasto(null)
    setPropuesta(null)
    setAviso('')
    setErrorCarga(null)
    setErrorConfirmacion(null)
    setSaldoError(null)
    setConfirmado(null)
  }

  async function cargarSoporte(evento) {
    evento.preventDefault()
    setErrorCarga(null)
    setAviso('')

    if (!archivo) {
      setErrorCarga(
        problemaLocal('SOPORTE_INVALIDO', 'Selecciona un soporte PDF, JPG o PNG.'),
      )
      return
    }
    if (!TIPOS_SOPORTE.includes(archivo.type)) {
      setErrorCarga(
        problemaLocal('SOPORTE_INVALIDO', 'El soporte debe ser PDF, JPG o PNG.'),
      )
      return
    }
    if (archivo.size > MAXIMO_SOPORTE) {
      setErrorCarga(
        problemaLocal('SOPORTE_INVALIDO', 'El soporte no puede superar 10 MB.'),
      )
      return
    }
    if (!formulario.rubroId) {
      setErrorCarga(
        problemaLocal('SOLICITUD_INVALIDA', 'Selecciona el rubro del gasto.'),
      )
      return
    }
    if (numeroDesdeDinero(formulario.valor) <= 0) {
      setErrorCarga(
        problemaLocal('SOLICITUD_INVALIDA', 'El valor debe ser mayor que cero.'),
      )
      return
    }
    if (!formulario.proveedorNombre.trim() || !formulario.proveedorNit.trim()) {
      setErrorCarga(
        problemaLocal('SOLICITUD_INVALIDA', 'Indica el proveedor y su NIT.'),
      )
      return
    }

    setPaso('registrando')
    try {
      const datos = new FormData()
      datos.append('soporte', archivo)
      datos.append('convenioId', convenioId)
      datos.append('rubroId', formulario.rubroId)
      datos.append('valor', Number(formulario.valor).toFixed(2))
      datos.append('fechaSoporte', formulario.fechaSoporte)
      datos.append('proveedorNombre', formulario.proveedorNombre.trim())
      datos.append('proveedorNit', formulario.proveedorNit.trim())
      datos.append('esAdministrativo', String(formulario.esAdministrativo))

      const creado = await solicitar('/soportes', { method: 'POST', formData: datos })
      setGasto(creado)
      setPaso('proponiendo')

      try {
        const propuestaIa = await solicitar(`/gastos/${creado.id}/propuesta`, {
          method: 'POST',
        })
        setPropuesta(propuestaIa)
        if (propuestaIa.rubroPropuestoId) {
          cambiar('rubroId', propuestaIa.rubroPropuestoId)
        }
      } catch (error) {
        if (error.codigo === 'LLM_NO_DISPONIBLE') {
          setAviso(`${mensajeDeError(error)} Puedes confirmar manualmente.`)
        } else {
          setErrorCarga(error)
        }
      }
      setPaso('confirmacion')
    } catch (error) {
      setErrorCarga(error)
      setPaso('formulario')
    }
  }

  async function confirmarGasto() {
    setConfirmando(true)
    setErrorConfirmacion(null)
    setSaldoError(null)
    try {
      const confirmadoApi = await solicitar(`/gastos/${gasto.id}/confirmacion`, {
        method: 'POST',
        json: {
          rubroId: formulario.rubroId,
          valor: Number(formulario.valor).toFixed(2),
          fechaSoporte: formulario.fechaSoporte,
          proveedorNombre: formulario.proveedorNombre.trim(),
          proveedorNit: formulario.proveedorNit.trim(),
          esAdministrativo: formulario.esAdministrativo,
        },
      })
      setConfirmado(confirmadoApi)
      setPaso('confirmado')
      queryClient.invalidateQueries({ queryKey: ['convenios'] })
      queryClient.invalidateQueries({ queryKey: ['convenio', convenioId] })
      queryClient.invalidateQueries({ queryKey: ['gastos', convenioId] })
    } catch (error) {
      if (error.codigo === 'SOBRE_EJECUCION') {
        const saldo = await solicitar(
          `/convenios/${convenioId}/rubros/${formulario.rubroId}/saldo`,
        ).catch(() => null)
        setSaldoError(saldo?.saldoDisponible ?? null)
      }
      setErrorConfirmacion(error)
    } finally {
      setConfirmando(false)
    }
  }

  if (paso === 'confirmado' && confirmado) {
    return (
      <section className="pagina">
        <div className="tarjeta exito" role="status">
          <h1>Gasto confirmado</h1>
          <p>
            La confirmación humana quedó registrada y el saldo del rubro se
            actualizó.
          </p>
          <dl className="datos-confirmacion">
            <div>
              <dt>Valor confirmado</dt>
              <dd className="destacado">{formatearDinero(confirmado.valor)}</dd>
            </div>
            <div>
              <dt>Saldo disponible resultante</dt>
              <dd className="destacado">
                {formatearDinero(confirmado.saldoRubro?.saldoDisponible)}
              </dd>
            </div>
            <div>
              <dt>Rubro</dt>
              <dd>{confirmado.saldoRubro?.nombre ?? '—'}</dd>
            </div>
            <div>
              <dt>Fecha del soporte</dt>
              <dd>{formatearFecha(confirmado.fechaSoporte)}</dd>
            </div>
          </dl>
          <div className="acciones">
            <Link className="boton" to={`/convenios/${convenioId}`}>
              Volver al convenio
            </Link>
            <button type="button" className="boton-secundario" onClick={reiniciar}>
              Cargar otro soporte
            </button>
          </div>
        </div>
      </section>
    )
  }

  const enProceso = paso === 'registrando' || paso === 'proponiendo'

  return (
    <section className="pagina">
      <nav className="migas" aria-label="Ruta">
        <Link to="/convenios">Convenios</Link>
        <span aria-hidden="true">/</span>
        <Link to={`/convenios/${convenioId}`}>{convenio.nombre}</Link>
        <span aria-hidden="true">/</span>
        <span>Cargar soporte</span>
      </nav>

      <header className="pagina-cabecera">
        <div>
          <h1>Cargar soporte</h1>
          <p>
            Sube la factura o el recibo. La IA extrae los datos y propone el
            rubro; tú confirmas.
          </p>
        </div>
      </header>

      {gasto ? (
        <div className="alerta alerta-info" role="status">
          Gasto propuesto creado para {gasto.proveedorNombre} por{' '}
          {formatearDinero(gasto.valor)}. Revisa la propuesta y confirma.
        </div>
      ) : null}

      {aviso ? (
        <div className="alerta alerta-aviso" role="status">
          {aviso}
        </div>
      ) : null}

      {errorCarga ? <ErrorPanel error={errorCarga} /> : null}

      <div className="rejilla-carga">
        <form className="tarjeta formulario" onSubmit={cargarSoporte}>
          <h2>Datos del gasto</h2>

          {!gasto ? (
            <label className="campo-archivo">
              Soporte (PDF, JPG o PNG, máximo 10 MB)
              <input
                key={claveArchivo}
                type="file"
                accept=".pdf,.jpg,.jpeg,.png,application/pdf,image/jpeg,image/png"
                onChange={(evento) => {
                  setArchivo(evento.target.files?.[0] ?? null)
                  setErrorCarga(null)
                }}
                disabled={enProceso}
              />
            </label>
          ) : (
            <p className="archivo-cargado">
              Soporte cargado: <strong>{gasto.soporte?.nombreArchivo}</strong>
            </p>
          )}

          <div className="rejilla-campos">
            <label>
              Fecha del soporte
              <input
                type="date"
                value={formulario.fechaSoporte}
                onChange={(evento) => cambiar('fechaSoporte', evento.target.value)}
                disabled={enProceso}
                required
              />
            </label>
            <label>
              Valor COP
              <input
                type="number"
                min="0.01"
                step="0.01"
                value={formulario.valor}
                onChange={(evento) => cambiar('valor', evento.target.value)}
                disabled={enProceso}
                required
              />
            </label>
            <label>
              Proveedor
              <input
                type="text"
                value={formulario.proveedorNombre}
                onChange={(evento) => cambiar('proveedorNombre', evento.target.value)}
                maxLength={200}
                disabled={enProceso}
                required
              />
            </label>
            <label>
              NIT del proveedor
              <input
                type="text"
                value={formulario.proveedorNit}
                onChange={(evento) => cambiar('proveedorNit', evento.target.value)}
                placeholder="900.123.456-6"
                disabled={enProceso}
                required
              />
            </label>
            <label>
              Rubro
              <select
                value={formulario.rubroId}
                onChange={(evento) => cambiar('rubroId', evento.target.value)}
                disabled={enProceso}
                required
              >
                {convenio.rubros.map((rubro) => (
                  <option key={rubro.id} value={rubro.id}>
                    {rubro.codigo} · {rubro.nombre} (saldo{' '}
                    {formatearDinero(rubro.saldoDisponible)})
                  </option>
                ))}
              </select>
            </label>
            <label className="campo-check">
              <input
                type="checkbox"
                checked={formulario.esAdministrativo}
                onChange={(evento) =>
                  cambiar('esAdministrativo', evento.target.checked)
                }
                disabled={enProceso}
              />
              Gasto administrativo
            </label>
          </div>

          {!gasto ? (
            <div className="acciones">
              <button type="submit" className="boton" disabled={enProceso}>
                {enProceso ? 'Procesando…' : 'Cargar soporte y pedir propuesta'}
              </button>
              <p className="nota">
                La IA solo propone. Nada se descuenta hasta que confirmes.
              </p>
            </div>
          ) : null}
        </form>

        <div className="columna-propuesta">
          {paso === 'proponiendo' ? (
            <Cargando mensaje="La IA está analizando el soporte…" />
          ) : null}
          {propuesta ? <PropuestaDetalle propuesta={propuesta} /> : null}
          {gasto && paso !== 'proponiendo' ? (
            <ConfirmacionGasto
              propuesta={propuesta}
              rubro={rubroSeleccionado}
              saldoResultante={saldoProyectado}
              saldoDisponible={saldoError}
              error={errorConfirmacion}
              confirmando={confirmando}
              onConfirmar={confirmarGasto}
            />
          ) : null}
        </div>
      </div>
    </section>
  )
}
