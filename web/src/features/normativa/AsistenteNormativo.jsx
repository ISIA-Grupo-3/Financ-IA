import { useState } from 'react'
import { useMutation } from '@tanstack/react-query'
import { solicitar } from '../../api/client'
import { formatearFecha } from '../../api/formato'
import ErrorPanel from '../../components/ErrorPanel'

function Cita({ cita }) {
  return (
    <li className="cita">
      <header>
        <strong>{cita.tituloDocumento}</strong>
        <span className="chip">versión {cita.versionDocumento}</span>
      </header>
      <p className="meta">
        {cita.articulo ? `Artículo ${cita.articulo}` : null}
        {cita.articulo && cita.seccion ? ' · ' : null}
        {cita.seccion ? cita.seccion : null}
      </p>
      <blockquote>{cita.fragmentoTexto}</blockquote>
      <p className="puntaje">
        Relevancia: {Number(cita.puntaje).toFixed(2).replace('.', ',')} (umbral
        0,75)
      </p>
    </li>
  )
}

export default function AsistenteNormativo() {
  const [pregunta, setPregunta] = useState('')
  const mutacion = useMutation({
    mutationFn: (texto) =>
      solicitar('/consultas-normativas', {
        method: 'POST',
        json: { pregunta: texto },
      }),
    onSuccess: () => setPregunta(''),
  })

  function enviar(evento) {
    evento.preventDefault()
    const texto = pregunta.trim()
    if (!texto) return
    mutacion.mutate(texto)
  }

  const respuesta = mutacion.data

  return (
    <section className="pagina">
      <header className="pagina-cabecera">
        <div>
          <h1>Asistente normativo</h1>
          <p>
            Consulta el corpus del RTE con citas verificables. Si ningún
            fragmento supera 0,75 de relevancia, la respuesta es SinFundamento.
          </p>
        </div>
      </header>

      <form className="tarjeta formulario" onSubmit={enviar}>
        <label>
          Pregunta
          <textarea
            value={pregunta}
            onChange={(evento) => setPregunta(evento.target.value)}
            rows={4}
            maxLength={1000}
            placeholder="¿Qué gastos admite el régimen tributario especial?"
            required
          />
        </label>
        <div className="acciones">
          <button type="submit" className="boton" disabled={mutacion.isPending}>
            {mutacion.isPending ? 'Consultando…' : 'Consultar con citas'}
          </button>
          <p className="nota">
            Las respuestas son orientativas y no constituyen concepto jurídico
            (SUP-03).
          </p>
        </div>
      </form>

      {mutacion.isError ? <ErrorPanel error={mutacion.error} /> : null}

      {respuesta ? (
        <article
          className={
            respuesta.estadoRespuesta === 'Fundamentada'
              ? 'tarjeta respuesta'
              : 'tarjeta respuesta respuesta-sin'
          }
          aria-live="polite"
        >
          <header className="respuesta-cabecera">
            <div>
              <h2>Respuesta</h2>
              <p className="meta">
                {formatearFecha(respuesta.createdAt)} · modelo{' '}
                {respuesta.modelo}
              </p>
            </div>
            <span
              className={
                respuesta.estadoRespuesta === 'Fundamentada'
                  ? 'insignia insignia-ok'
                  : 'insignia insignia-aviso'
              }
            >
              {respuesta.estadoRespuesta}
            </span>
          </header>

          {respuesta.estadoRespuesta === 'Fundamentada' ? (
            <p className="texto-respuesta">{respuesta.respuesta}</p>
          ) : (
            <div className="alerta alerta-aviso" role="status">
              Sin fundamento: ningún fragmento del corpus supera el umbral de
              relevancia de 0,75. No hay conclusión normativa.
            </div>
          )}

          <dl className="datos-respuesta">
            <div>
              <dt>Umbral</dt>
              <dd>{Number(respuesta.umbralRelevancia).toFixed(2).replace('.', ',')}</dd>
            </div>
            <div>
              <dt>Mejor puntaje</dt>
              <dd>
                {respuesta.mejorPuntaje === null ||
                respuesta.mejorPuntaje === undefined
                  ? '—'
                  : Number(respuesta.mejorPuntaje).toFixed(2).replace('.', ',')}
              </dd>
            </div>
            <div>
              <dt>Citas</dt>
              <dd>{respuesta.citas.length}</dd>
            </div>
          </dl>

          {respuesta.citas.length ? (
            <>
              <h3>Citas verificables</h3>
              <ul className="lista-citas">
                {respuesta.citas.map((cita) => (
                  <Cita key={cita.id} cita={cita} />
                ))}
              </ul>
            </>
          ) : null}
        </article>
      ) : null}
    </section>
  )
}
