import { Link, useParams } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { solicitar } from '../../api/client'
import {
  formatearDinero,
  formatearFecha,
  formatearPorcentaje,
  porcentajeEjecutado,
} from '../../api/formato'
import Cargando from '../../components/Cargando'
import ErrorPanel from '../../components/ErrorPanel'
import Vacio from '../../components/Vacio'

function EstadoGasto({ estado }) {
  const clase =
    estado === 'Confirmado'
      ? 'insignia insignia-ok'
      : estado === 'Anulado'
        ? 'insignia insignia-error'
        : 'insignia insignia-pendiente'
  return <span className={clase}>{estado}</span>
}

export default function DetalleConvenio() {
  const { convenioId } = useParams()
  const convenioQuery = useQuery({
    queryKey: ['convenio', convenioId],
    queryFn: () => solicitar(`/convenios/${convenioId}`),
  })
  const gastosQuery = useQuery({
    queryKey: ['gastos', convenioId],
    queryFn: () => solicitar(`/gastos?convenioId=${convenioId}&page=1&pageSize=100`),
  })

  if (convenioQuery.isPending) return <Cargando mensaje="Cargando convenio…" />
  if (convenioQuery.isError) {
    return (
      <section className="pagina">
        <ErrorPanel error={convenioQuery.error} />
        <Link to="/convenios">Volver a convenios</Link>
      </section>
    )
  }

  const convenio = convenioQuery.data
  const rubros = new Map(convenio.rubros.map((rubro) => [rubro.id, rubro]))

  return (
    <section className="pagina">
      <nav className="migas" aria-label="Ruta">
        <Link to="/convenios">Convenios</Link>
        <span aria-hidden="true">/</span>
        <span>{convenio.nombre}</span>
      </nav>

      <header className="pagina-cabecera">
        <div>
          <h1>{convenio.nombre}</h1>
          <p>
            Vigencia {formatearFecha(convenio.vigenciaInicio)} –{' '}
            {formatearFecha(convenio.vigenciaFin)} ·{' '}
            {formatearPorcentaje(convenio.porcentajeAdministrativo)} administrativo
          </p>
        </div>
        <Link className="boton" to={`/convenios/${convenio.id}/soportes/nuevo`}>
          Cargar soporte
        </Link>
      </header>

      <div className="panel-resumen">
        <div>
          <p className="etiqueta">Monto del convenio</p>
          <p className="cifra">{formatearDinero(convenio.monto)}</p>
        </div>
        <div>
          <p className="etiqueta">Ejecutado administrativo</p>
          <p className="cifra">
            {formatearDinero(convenio.ejecutadoAdministrativo)}
          </p>
          <p className="meta">
            Límite {formatearDinero(convenio.limiteAdministrativo)}
          </p>
        </div>
        <div>
          <p className="etiqueta">Versión del convenio</p>
          <p className="cifra">{convenio.version}</p>
          <p className="meta">Bloqueo optimista (AD-06)</p>
        </div>
      </div>

      <h2>Saldos por rubro</h2>
      <div className="rejilla-rubros">
        {convenio.rubros.map((rubro) => {
          const avance = porcentajeEjecutado(rubro.ejecutado, rubro.tope)
          return (
            <article className="tarjeta-compacta" key={rubro.id}>
              <header>
                <strong>
                  {rubro.codigo} · {rubro.nombre}
                </strong>
                <span className="destacado">{formatearDinero(rubro.saldoDisponible)}</span>
              </header>
              <div
                className="barra"
                role="progressbar"
                aria-valuemin={0}
                aria-valuemax={100}
                aria-valuenow={Math.round(avance)}
                aria-label={`Ejecución del rubro ${rubro.nombre}`}
              >
                <span style={{ width: `${avance}%` }} />
              </div>
              <p className="meta">
                Tope {formatearDinero(rubro.tope)} · Ejecutado{' '}
                {formatearDinero(rubro.ejecutado)}
              </p>
            </article>
          )
        })}
      </div>

      <h2>Gastos del convenio</h2>
      {gastosQuery.isPending ? (
        <Cargando mensaje="Cargando gastos…" />
      ) : gastosQuery.isError ? (
        <ErrorPanel error={gastosQuery.error} />
      ) : !gastosQuery.data?.items?.length ? (
        <Vacio titulo="Sin gastos registrados">
          Carga un soporte para crear el primer gasto propuesto.
        </Vacio>
      ) : (
        <div className="tabla-envoltura">
          <table>
            <thead>
              <tr>
                <th>Fecha soporte</th>
                <th>Proveedor</th>
                <th>Rubro</th>
                <th className="numerico">Valor</th>
                <th>Estado</th>
                <th>Soporte</th>
              </tr>
            </thead>
            <tbody>
              {gastosQuery.data.items.map((gasto) => {
                const rubro = gasto.rubroId ? rubros.get(gasto.rubroId) : null
                return (
                  <tr key={gasto.id}>
                    <td>{formatearFecha(gasto.fechaSoporte)}</td>
                    <td>
                      {gasto.proveedorNombre}
                      <span className="meta bloque">{gasto.proveedorNit}</span>
                    </td>
                    <td>
                      {rubro ? `${rubro.codigo} · ${rubro.nombre}` : 'Sin imputar'}
                    </td>
                    <td className="numerico">{formatearDinero(gasto.valor)}</td>
                    <td>
                      <EstadoGasto estado={gasto.estado} />
                    </td>
                    <td className="soporte-nombre">
                      {gasto.soporte?.nombreArchivo ?? '—'}
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
      )}
    </section>
  )
}
