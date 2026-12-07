"""Carga y chunking por artículo del corpus normativo versionado (RF-10)."""

from __future__ import annotations

import hashlib
import re
from datetime import date
from pathlib import Path
from uuid import NAMESPACE_URL, UUID, uuid5

import yaml

from financia.contexts.asesoria_normativa.domain.documento_fuente import (
    DocumentoFuente,
    Fragmento,
)

_FRONTMATTER = re.compile(r"\A---\s*\n(.*?)\n---\s*\n(.*)\Z", re.DOTALL)
_SECCION = re.compile(r"(?m)^##\s+")
_METADATOS = re.compile(
    r"\A\s*<!--\s*\n(.*?)\n\s*-->\s*\n(.*)\Z", re.DOTALL
)


class CorpusInvalidoError(ValueError):
    """El archivo del corpus no cumple el formato versionado."""


def _id_documento(titulo: str, version: int) -> UUID:
    return uuid5(NAMESPACE_URL, f"financia:corpus:{titulo}:{version}")


class CorpusLoader:
    """Lee los Markdown de `corpus/` y produce DocumentosFuente inmutables."""

    def __init__(self, directorio: Path | str) -> None:
        self._directorio = Path(directorio)

    def cargar(self) -> list[DocumentoFuente]:
        if not self._directorio.is_dir():
            raise CorpusInvalidoError(
                f"No existe el directorio de corpus: {self._directorio}"
            )
        documentos = [
            self._cargar_archivo(ruta)
            for ruta in sorted(self._directorio.glob("*.md"))
            if ruta.name.lower() != "readme.md"
        ]
        if not documentos:
            raise CorpusInvalidoError(
                f"El corpus no contiene documentos Markdown en {self._directorio}"
            )
        return documentos

    def _cargar_archivo(self, ruta: Path) -> DocumentoFuente:
        texto = ruta.read_text(encoding="utf-8").replace("\r\n", "\n")
        coincidencia = _FRONTMATTER.match(texto)
        if coincidencia is None:
            raise CorpusInvalidoError(
                f"{ruta.name}: falta el frontmatter YAML del documento"
            )
        metadatos = yaml.safe_load(coincidencia.group(1)) or {}
        cuerpo = coincidencia.group(2)

        titulo = str(metadatos.get("documento") or "").strip()
        if not titulo:
            raise CorpusInvalidoError(f"{ruta.name}: falta 'documento'")
        try:
            version = int(metadatos["version"])
            vigente_desde = date.fromisoformat(str(metadatos["vigente_desde"]))
        except (KeyError, TypeError, ValueError) as exc:
            raise CorpusInvalidoError(
                f"{ruta.name}: 'version' o 'vigente_desde' inválidos"
            ) from exc
        tipo_fuente = str(metadatos.get("tipo_fuente") or "").strip()
        if not tipo_fuente:
            raise CorpusInvalidoError(f"{ruta.name}: falta 'tipo_fuente'")

        documento_id = _id_documento(titulo, version)
        fragmentos: list[Fragmento] = []
        secciones = _SECCION.split(cuerpo)[1:]
        if not secciones:
            raise CorpusInvalidoError(
                f"{ruta.name}: no contiene secciones '## ' con fragmentos"
            )
        for orden, seccion in enumerate(secciones, start=1):
            lineas = seccion.splitlines()
            encabezado = lineas[0].strip() if lineas else ""
            resto = "\n".join(lineas[1:])
            metadatos_fragmento = _METADATOS.match(resto)
            if metadatos_fragmento is None:
                raise CorpusInvalidoError(
                    f"{ruta.name}: la sección '{encabezado}' no tiene metadatos"
                )
            datos = yaml.safe_load(metadatos_fragmento.group(1)) or {}
            contenido = (
                f"{encabezado}\n\n{metadatos_fragmento.group(2).strip()}"
            ).strip()
            seccion_texto = str(datos.get("seccion") or "").strip()
            pagina = datos.get("pagina")
            if pagina is not None:
                try:
                    pagina_texto = f"p. {int(pagina)}"
                except (TypeError, ValueError) as exc:
                    raise CorpusInvalidoError(
                        f"{ruta.name}: 'pagina' inválida en '{encabezado}'"
                    ) from exc
                seccion_texto = (
                    f"{seccion_texto}; {pagina_texto}"
                    if seccion_texto
                    else pagina_texto
                )
            fragmentos.append(
                Fragmento(
                    id=uuid5(
                        NAMESPACE_URL,
                        f"{documento_id}:fragmento:{orden}",
                    ),
                    documento_fuente_id=documento_id,
                    orden=orden,
                    contenido=contenido,
                    articulo=(
                        str(datos["articulo"]).strip()
                        if datos.get("articulo")
                        else None
                    ),
                    seccion=seccion_texto or None,
                )
            )

        return DocumentoFuente(
            id=documento_id,
            titulo=titulo,
            tipo_fuente=tipo_fuente,
            version=version,
            vigente_desde=vigente_desde,
            hash_sha256=hashlib.sha256(ruta.read_bytes()).hexdigest(),
            fragmentos=tuple(fragmentos),
        )
