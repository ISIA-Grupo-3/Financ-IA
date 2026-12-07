"""Generación de la respuesta normativa: Gemini real y simulado extractivo."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from financia.contexts.asesoria_normativa.application.ports import (
    FragmentoRecuperado,
)
from financia.contexts.asesoria_normativa.application.rag_errors import (
    GeneracionError,
)
from financia.contexts.asesoria_normativa.infrastructure.normativa_prompt import (
    NormativaPromptLoader,
    PromptNormativa,
)


def _contexto(fragmentos: Sequence[FragmentoRecuperado]) -> str:
    bloques = []
    for indice, fragmento in enumerate(fragmentos, start=1):
        referencia = fragmento.articulo or fragmento.seccion or "sección"
        bloques.append(
            f"[FRAGMENTO {indice}] {fragmento.documento_titulo} | "
            f"versión {fragmento.version_documento} | {referencia} | "
            f"puntaje {fragmento.puntaje}\n{fragmento.contenido}"
        )
    return "\n\n".join(bloques)


class GeminiLLMAdapter:
    """Redacta la respuesta con Gemini, siempre anclada a los Fragmentos."""

    proveedor = "gemini"

    def __init__(
        self,
        *,
        api_key: str | None,
        modelo: str,
        timeout_segundos: float = 12.0,
        prompt_loader: NormativaPromptLoader | None = None,
        cliente: Any | None = None,
    ) -> None:
        self.modelo = modelo
        self._api_key = api_key
        self._timeout_segundos = timeout_segundos
        self._prompt: PromptNormativa = (
            prompt_loader or NormativaPromptLoader()
        ).cargar()
        self.version_prompt = self._prompt.version
        self.prompt_hash = self._prompt.hash_sha256
        self._cliente = cliente

    def _obtener_cliente(self) -> Any:
        if self._cliente is not None:
            return self._cliente
        if not self._api_key:
            raise GeneracionError(
                "GEMINI_API_KEY no está configurada; se usará respuesta "
                "extractiva."
            )
        try:
            from google import genai
            from google.genai import types

            self._cliente = genai.Client(
                api_key=self._api_key,
                http_options=types.HttpOptions(
                    timeout=int(self._timeout_segundos * 1000)
                ),
            )
        except Exception as exc:  # noqa: BLE001 - se traduce al puerto
            raise GeneracionError(
                "No fue posible inicializar el cliente de Gemini."
            ) from exc
        return self._cliente

    async def generar(
        self,
        *,
        pregunta: str,
        fragmentos: Sequence[FragmentoRecuperado],
    ) -> str:
        from google.genai import types

        cliente = self._obtener_cliente()
        contenido = (
            f"{self._prompt.texto}\n\n"
            f"PREGUNTA DEL USUARIO:\n{pregunta}\n\n"
            f"FRAGMENTOS RECUPERADOS:\n{_contexto(fragmentos)}"
        )
        try:
            respuesta = await cliente.aio.models.generate_content(
                model=self.modelo,
                contents=contenido,
                config=types.GenerateContentConfig(
                    temperature=0,
                    http_options=types.HttpOptions(
                        timeout=int(self._timeout_segundos * 1000)
                    ),
                ),
            )
        except Exception as exc:  # noqa: BLE001 - red, cuota o modelo
            raise GeneracionError(
                f"Gemini no respondió ({type(exc).__name__})."
            ) from exc
        texto = getattr(respuesta, "text", None)
        if not texto or not texto.strip():
            raise GeneracionError("Gemini devolvió una respuesta vacía.")
        return texto


class SimulatedLLMAdapter:
    """Respuesta extractiva determinista para pruebas y demostración local."""

    proveedor = "simulated"
    modelo = "simulado-extractivo"

    def __init__(
        self, prompt_loader: NormativaPromptLoader | None = None
    ) -> None:
        self._prompt = (prompt_loader or NormativaPromptLoader()).cargar()
        self.version_prompt = self._prompt.version
        self.prompt_hash = self._prompt.hash_sha256

    async def generar(
        self,
        *,
        pregunta: str,
        fragmentos: Sequence[FragmentoRecuperado],
    ) -> str:
        principal = fragmentos[0]
        referencia = principal.articulo or principal.seccion or "sección"
        texto = principal.contenido.strip()
        if len(texto) > 1200:
            texto = texto[:1200].rstrip() + "…"
        return (
            f"De acuerdo con {principal.documento_titulo} ({referencia}, "
            f"versión {principal.version_documento}): {texto}"
        )
