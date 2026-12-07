"""Corrida manual de consultas normativas con citas y latencias por etapa.

Uso:
    .venv\\Scripts\\python.exe scripts/rag/consultas_demo.py
    .venv\\Scripts\\python.exe scripts/rag/consultas_demo.py --repeticiones 3

Imprime JSON verificable con estado, citas (documento, versión, artículo,
sección y puntaje), latencias de recuperación/generación y P50/P95. No imprime
la clave ni la cadena de conexión.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
from pathlib import Path

_RAIZ = Path(__file__).resolve().parents[2]
if str(_RAIZ / "src") not in sys.path:
    sys.path.insert(0, str(_RAIZ / "src"))

from financia.api.composition import (  # noqa: E402
    crear_embedding_provider,
    crear_generador_normativo,
)
from financia.contexts.asesoria_normativa.application.responder_consulta import (  # noqa: E402
    ResponderConsulta,
)
from financia.contexts.asesoria_normativa.infrastructure.rag_repository import (  # noqa: E402
    RagSqlAlchemyRepository,
)
from financia.contexts.asesoria_normativa.infrastructure.repositories import (  # noqa: E402
    ConsultaNormativaSqlAlchemyRepository,
)
from financia.shared.domain.ids import nuevo_id  # noqa: E402
from financia.shared.infrastructure.config import get_settings  # noqa: E402
from financia.shared.infrastructure.db import (  # noqa: E402
    cerrar_engine,
    crear_engine,
)
from financia.shared.infrastructure.schema import crear_sessionmaker  # noqa: E402

PREGUNTAS = (
    "¿Qué entidades sin ánimo de lucro pueden solicitar la calificación al "
    "régimen tributario especial?",
    "¿Cómo actualizan anualmente su calificación de contribuyentes del régimen "
    "tributario especial en el RUT?",
    "¿Qué entidades deben registrarse en el aplicativo web que señale la DIAN "
    "para ser calificadas en el régimen tributario especial?",
)


def _database_url() -> str:
    url = os.environ.get("DATABASE_URL")
    if not url:
        from dotenv import dotenv_values

        url = dotenv_values(_RAIZ / ".env").get("DATABASE_URL")
    if not url:
        raise RuntimeError("Define DATABASE_URL o crea .env")
    return url.replace("@db:", "@localhost:")


def _percentil(valores: list[float], proporcion: float) -> float:
    ordenados = sorted(valores)
    indice = max(0, min(len(ordenados) - 1, int(proporcion * len(ordenados)) - 1))
    return round(ordenados[indice], 2)


async def ejecutar(repeticiones: int, salida: Path | None) -> int:
    os.environ["DATABASE_URL"] = _database_url()
    settings = get_settings()
    engine = crear_engine(settings.database_url)
    recuperaciones: list[float] = []
    generaciones: list[float] = []
    totales: list[float] = []
    salidas: list[dict] = []
    try:
        fabrica = crear_sessionmaker(engine)
        async with fabrica() as session:
            for repeticion in range(1, repeticiones + 1):
                for pregunta in PREGUNTAS:
                    resultado = await ResponderConsulta(
                        recuperador=RagSqlAlchemyRepository(session),
                        consultas=ConsultaNormativaSqlAlchemyRepository(session),
                        embeddings=crear_embedding_provider(settings),
                        llm=crear_generador_normativo(settings),
                    ).ejecutar(
                        organizacion_id=nuevo_id(),
                        pregunta=pregunta,
                    )
                    await session.commit()
                    consulta = resultado.consulta
                    recuperaciones.append(resultado.latencia_recuperacion_ms)
                    generaciones.append(resultado.latencia_generacion_ms)
                    totales.append(
                        resultado.latencia_recuperacion_ms
                        + resultado.latencia_generacion_ms
                    )
                    salidas.append(
                        {
                            "repeticion": repeticion,
                            "consultaId": str(consulta.id),
                            "pregunta": consulta.pregunta,
                            "estadoRespuesta": consulta.estado_respuesta.value,
                            "respuesta": consulta.respuesta,
                            "umbralRelevancia": float(consulta.umbral_relevancia),
                            "mejorPuntaje": (
                                float(consulta.mejor_puntaje)
                                if consulta.mejor_puntaje is not None
                                else None
                            ),
                            "modelo": consulta.modelo,
                            "degradadoLexico": resultado.degradado_lexico,
                            "citas": [
                                {
                                    "documento": cita.titulo_documento,
                                    "version": cita.version_documento,
                                    "articulo": cita.articulo,
                                    "seccion": cita.seccion,
                                    "puntaje": float(cita.puntaje),
                                    "fragmento": cita.fragmento_texto[:240],
                                }
                                for cita in consulta.citas
                            ],
                            "latenciaRecuperacionMs": (
                                resultado.latencia_recuperacion_ms
                            ),
                            "latenciaGeneracionMs": (
                                resultado.latencia_generacion_ms
                            ),
                        }
                    )
    finally:
        await cerrar_engine(engine)

    resumen = {
        "muestras": len(totales),
        "p50TotalMs": _percentil(totales, 0.50),
        "p95TotalMs": _percentil(totales, 0.95),
        "p95RecuperacionMs": _percentil(recuperaciones, 0.95),
        "p95GeneracionMs": _percentil(generaciones, 0.95),
    }
    texto = json.dumps(
        {"resumen": resumen, "consultas": salidas},
        ensure_ascii=False,
        indent=2,
    )
    if salida is not None:
        salida.parent.mkdir(parents=True, exist_ok=True)
        salida.write_text(texto, encoding="utf-8")
    print(texto)
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--repeticiones",
        type=int,
        default=3,
        help="Repeticiones de cada pregunta para calcular P95.",
    )
    parser.add_argument(
        "--salida",
        type=Path,
        default=_RAIZ / "evidence" / "e2" / "pl-07-consultas.json",
        help="Archivo UTF-8 con la evidencia JSON.",
    )
    args = parser.parse_args()
    return asyncio.run(ejecutar(max(1, args.repeticiones), args.salida))


if __name__ == "__main__":
    raise SystemExit(main())
