import { Link } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { solicitar } from '../../api/client'
import {
  formatearDinero,
  formatearFecha,
  porcentajeEjecutado,
} from '../../api/formato'
import Cargando from '../../components/Cargando'
import ErrorPanel from '../../components/ErrorPanel'
import Vacio from '../../components/Vacio'

function BarraRubro({ rubro }) {
  const avance = porcentajeEjecutado(rubro.ejecutado, rubro.tope)
  return (
    <div className="rubro-fila">
      <div className="rubro-cabecera">
        <span>
          <strong>{rubro.codigo}</strong> {rubro.nombre}
        </span>
        <span className="rubro-saldo">
          Saldo {formatearDinero(rubro.saldoDisponible)}
        </span>
      </div>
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
      <div className="rubro-detalle">
        <span>Ejecutado {formatearDinero(rubro.ejecutado)}</span>
        <span>Tope {formatearDinero(rubro.tope)}</span>
      </div>
    </div>
  )
}

export default function ListaConvenios() {
  const { data, isPending, isError, error, refetch } = useQuery({
    queryKey: ['convenios'],
    queryFn: () => solicitar('/convenios?page=1&pageSize=100'),
  })

  if (isPending) return <Cargando mensaje="Cargando convenios y saldos…" />
  if (isError) {
    return (
      <section className="pagina">
        <ErrorPanel error={error} />
        <button type="button" onClick={() => refetch()}>
          Reintentar
        </button>
      </section>
    )
  }
  if (!data?.items?.length) {
    return (
      <section className="pagina">
        <h1>Convenios y saldos</h1>
        <Vacio titulo="Aún no hay convenios">
          Registra un donante y un convenio desde la API, o ejecuta el seed de
          demostración, para ver aquí los saldos por rubro.
        </Vacio>
      </section>
    )
  }

  return (
    <section className="pagina">
      <header className="pagina-cabecera">
        <div>
          <h1>Convenios y saldos</h1>
          <p>
            Fondo restringido por donante, tope ejecutado y saldo disponible por
            rubro.
          </p>
        </div>
        <span className="contador">{data.total} convenios</span>
      </header>

      <div className="rejilla-convenios">
        {data.items.map((convenio) => (
          <article className="tarjeta" key={convenio.id}>
            <header className="tarjeta-cabecera">
              <div>
                <h2>
                  <Link to={`/convenios/${convenio.id}`}>{convenio.nombre}</Link>
                </h2>
                <p className="meta">
                  Vigencia {formatearFecha(convenio.vigenciaInicio)} –{' '}
                  {formatearFecha(convenio.vigenciaFin)}
                </p>
              </div>
              <span className="chip">v{convenio.version}</span>
            </header>

            <dl className="datos-convenio">
              <div>
                <dt>Monto</dt>
                <dd>{formatearDinero(convenio.monto)}</dd>
              </div>
              <div>
                <dt>Límite administrativo</dt>
                <dd>{formatearDinero(convenio.limiteAdministrativo)}</dd>
              </div>
              <div>
                <dt>Ejecutado administrativo</dt>
                <dd>{formatearDinero(convenio.ejecutadoAdministrativo)}</dd>
              </div>
            </dl>

            <div className="rubros">
              {convenio.rubros.map((rubro) => (
                <BarraRubro key={rubro.id} rubro={rubro} />
              ))}
            </div>

            <footer className="tarjeta-pie">
              <Link className="boton" to={`/convenios/${convenio.id}`}>
                Ver detalle y gastos
              </Link>
            </footer>
          </article>
        ))}
      </div>
    </section>
  )
}
