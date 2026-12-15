# Data Model: Skills de verificación/evals/seguridad y revisión humana (Entregable 3, punto 4)

**Branch**: `010-skills-revision-humana` | **Date**: 2026-12-15 | **Spec**: [spec.md](spec.md)

## 1. Entidades del proceso (no del dominio)

Las entidades siguientes pertenecen a la capa de control sobre la IA del
Entregable 3. No se agregan a `docs/specs/sdd/domain-model.yaml` ni alteran
la RTM (principio I de la constitución).

### SkillVerificacion

Verificador determinista versionado en `skills/<nombre>/`.

| Atributo | Tipo | Descripción |
| :--- | :--- | :--- |
| `nombre` | str | Identificador kebab-case (`test-quality-guard`, `seg-code-audit`). |
| `comando` | str | Comando ejecutable único documentado en `SKILL.md`. |
| `entrada` | list[Path] | Árbol que audita (por defecto `tests/` o el repo versionado). |
| `reglas` | list[Regla] | Dimensiones o verificaciones que ejecuta. |
| `códigos_salida` | 0/1/2 | 0 pass, 1 fail, 2 no puede ejecutarse. |
| `evidencia` | Path | Archivo de `evidence/e3/` que produce la corrida oficial. |
| `revision_humana` | Path | `REVISION.md` con el registro de la revisión. |

Relación: `SkillVerificacion` 1..N `Regla`; `Regla` 1..N `Hallazgo`.

### DimensionCalidad (test-quality-guard)

| Atributo | Tipo | Descripción |
| :--- | :--- | :--- |
| `nombre` | enum | `pruebas_enganosas`, `trazabilidad_requisitos`, `casos_borde`. |
| `veredicto` | Pass/Fail/Error | Por dimensión (SK-01, SK-02). |
| `calificacion` | 1..5 \| null | Mapeada desde `Rubrica` solo en `pruebas_enganosas` y `cobertura_casos_borde`; null en `trazabilidad_requisitos` (binaria por política E2-04). |
| `hallazgos` | list[Hallazgo] | Con archivo y línea. |

### VerificacionSeguridad (seg-code-audit)

| Atributo | Tipo | Descripción |
| :--- | :--- | :--- |
| `nombre` | enum | `bateria_seguridad`, `dependencias`, `secretos`. |
| `veredicto` | Pass/Fail/Error | Por verificación (SK-05, SK-06). |
| `modo` | str | p. ej. `snapshot`/`pip-audit` en dependencias; `offline` por defecto. |
| `no_medido` | bool + motivo | Nunca Pass por omisión (SEG-10). |

### Hallazgo

| Atributo | Tipo | Descripción |
| :--- | :--- | :--- |
| `tipo` | str | Patrón detectado (engaño, huérfana, secreto, CVE...). |
| `archivo` / `linea` | str / int | Localización en el árbol auditado. |
| `detalle` | str | Mensaje revisable por un humano. |

### HallazgoSecreto

Especialización de `Hallazgo` para el barrido de secretos: `patron`
(regex disparada), `archivo`, `linea`, `fragmento` (recortado, sin eco del
secreto completo) y `severidad`.

### InformeRevisionHumana

| Atributo | Tipo | Descripción |
| :--- | :--- | :--- |
| `defecto` | str | Qué generó la IA (defecto oculto, falso positivo, brecha). |
| `deteccion` | str | Dónde/se detectó (verificador, corrida, revisión). |
| `correccion` | str | Quién/cómo intervino el equipo. |
| `evidencia` | Path | Fuente real: PL-15/PL-16, `evidence/`, código, commit. |

### RegistroRevisionSkill (`REVISION.md`)

Estructura heredada de `skills/arch-guard/REVISION.md`: (1) decisiones de
alcance con revisión humana, (2) informe de revisión de la primera versión
(tabla defecto → tipo → detección → corrección), (3) verificación sobre el
repo real (comando + salida), (4) mutaciones de regresión sobre copia,
(5) riesgos abiertos.

## 2. Diagrama de relaciones

```mermaid
erDiagram
    SKILL_VERIFICACION ||--o{ REGLA : ejecuta
    REGLA ||--o{ HALLAZGO : produce
    HALLAZGO ||--|| HALLAZGO_SECRETO : "especializa (seg-code-audit)"
    SKILL_VERIFICACION ||--|| REGISTRO_REVISION : "revisada por (REVISION.md)"
    SKILL_VERIFICACION ||--o| EVIDENCIA : "corrida oficial (evidence/e3/)"
    INFORME_REVISION_HUMANA ||--o{ FUENTE_REAL : cita
    FUENTE_REAL ||--|| BITACORA_PL : "PL-15/PL-16"
    FUENTE_REAL ||--|| EVIDENCIA : "evidence/e3|evidence/e2"
```

## 3. Contratos con entidades previas

| Entidad previa | Spec | Relación |
| :--- | :--- | :--- |
| `Rubrica` | 008 | `test-quality-guard` mapea hallazgos a su escala 1-5 en 2 de 4 dimensiones; las otras 2 siguen en el LLM-as-a-Judge. |
| `TareaDorado` / `CriterioAceptacion` | 008 | La Skill evalúa también artefactos del Golden Dataset (T-CTRL-02 debe ser detectado). |
| `PruebaNegativa` | 009 | `seg-code-audit` las ejecuta como V-batería (`tests/security`, marcador `seg`). |
| `AuditoriaDependencias` | 009 | `seg-code-audit` la invoca (offline por defecto); "no medido" hereda SEG-10. |
| `VeredictoGrader` | 008 | Las 2 Skills nuevas son verificaciones más de `verificar_repo` (SK-11). |
