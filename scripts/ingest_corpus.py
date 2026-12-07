"""Ingesta idempotente del corpus normativo versionado.

Uso:
    .venv\\Scripts\\python.exe scripts/ingest_corpus.py
    .venv\\Scripts\\python.exe scripts/ingest_corpus.py --corpus-dir corpus

Si `EMBEDDING_MODE=simulated` o el proveedor falla, los Fragmentos se guardan
con vector nulo y la consulta degrada a búsqueda léxica; el motivo queda en el
log JSON y en la salida del script.
"""

from __future__ import annotations

import argparse
import asyncio
import os
import sys
from pathlib import Path

_RAIZ = Path(__file__).resolve().parents[1]
if str(_RAIZ / "src") not in sys.path:
    sys.path.insert(0, str(_RAIZ / "src"))

from financia.api.composition import crear_embedding_provider  # noqa: E402
from financia.contexts.asesoria_normativa.application.indexar_corpus import (  # noqa: E402
    IndexarCorpus,
)
from financia.contexts.asesoria_normativa.infrastructure.corpus_loader import (  # noqa: E402
    CorpusLoader,
)
from financia.contexts.asesoria_normativa.infrastructure.repositories import (  # noqa: E402
    DocumentoFuenteSqlAlchemyRepository,
)
from financia.shared.infrastructure.config import get_settings  # noqa: E402
from financia.shared.infrastructure.db import (  # noqa: E402
    cerrar_engine,
    crear_engine,
)
from financia.shared.infrastructure.schema import (  # noqa: E402
    crear_esquema,
    crear_sessionmaker,
)


def _database_url() -> str:
    url = os.environ.get("DATABASE_URL")
    if not url:
        from dotenv import dotenv_values

        url = dotenv_values(_RAIZ / ".env").get("DATABASE_URL")
    if not url:
        raise RuntimeError("Define DATABASE_URL o crea .env")
    return url.replace("@db:", "@localhost:")


async def ingerir(directorio: Path) -> int:
    os.environ["DATABASE_URL"] = _database_url()
    settings = get_settings()
    documentos = CorpusLoader(directorio).cargar()
    engine = crear_engine(settings.database_url)
    try:
        await crear_esquema(engine)
        fabrica = crear_sessionmaker(engine)
        async with fabrica() as session:
            resultado = await IndexarCorpus(
                repositorio=DocumentoFuenteSqlAlchemyRepository(session),
                embeddings=crear_embedding_provider(settings),
            ).ejecutar(documentos)
            await session.commit()
    finally:
        await cerrar_engine(engine)

    print("Ingesta de corpus completada:")
    print(f"  documentos_nuevos: {resultado.documentos_nuevos}")
    print(f"  documentos_omitidos: {resultado.documentos_omitidos}")
    print(f"  fragmentos_indexados: {resultado.fragmentos_indexados}")
    print(f"  degradado: {resultado.degradado}")
    if resultado.motivo_degradacion:
        print(f"  motivo_degradacion: {resultado.motivo_degradacion}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--corpus-dir",
        type=Path,
        default=_RAIZ / "corpus",
        help="Directorio con los Markdown versionados del corpus.",
    )
    args = parser.parse_args()
    return asyncio.run(ingerir(args.corpus_dir))


if __name__ == "__main__":
    raise SystemExit(main())
