# Contrato: Marcador `seg()` y trazabilidad de pruebas de seguridad (SEG-05)

**Branch**: `009-seguridad-codigo-ia` | **Date**: 2026-12-15

## Declaración

Toda prueba de seguridad de `tests/security/` MUST declarar el requisito de
proceso que verifica con el marcador propio:

```python
import pytest

@pytest.mark.seg("SEG-08")
async def test_lectura_cross_tenant_convenio(cliente_api, org_sembrada):
    """V1 — control de acceso roto: un usuario de otra organización no
    puede leer el convenio ajeno (SEG-03, SEG-08)."""
    ...
```

## Reglas

1. **Marcador**: `@pytest.mark.seg("SEG-xx")` registrado en `pyproject.toml`
   (`markers`). El id MUST existir en `specs/009-seguridad-codigo-ia/spec.md`
   (regex `- **SEG-\d{2}**`); una referencia inexistente es inválida.
2. **Vector**: el docstring de la prueba MUST nombrar el vector (`V1`..`V4`)
   que ataca.
3. **Huérfanas**: `bdd-pytest-sync` (Skill existente, extendida) trata un id
   `SEG-xx` válido como trazabilidad declarada: la prueba no es huérfana y
   cuenta en `pruebas_trazadas`. Un id inválido o la ausencia de marcador
   cuentan como huérfana → `verificar_trazabilidad_pruebas.py` falla → el
   commit se bloquea (E2-04).
4. **No interferencia**: el emparejamiento escenario↔prueba y la política
   `--strict` de escenarios Must no cambian; los ids SEG no existen en los
   `.feature` ni en `requirements.yaml` y no alteran la RTM del dominio.
5. **Modo antes/después**: la prueba que usa un control deliberadamente
   relajado (doble vulnerable en fixture) MUST declararlo en su docstring con
   la frase exacta `control relajado` (SEG-06).

## Verificación

```bash
.venv/bin/python -m pytest tests/security -m seg -q        # solo la batería
.venv/bin/python scripts/verificar_trazabilidad_pruebas.py # trazabilidad SEG incluida
```

Salida esperada: 20 passed; trazabilidad con 0 huérfanas y 0 referencias
inválidas.
