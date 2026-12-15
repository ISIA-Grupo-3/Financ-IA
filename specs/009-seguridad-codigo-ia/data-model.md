# Data Model: Seguridad del código generado por IA (Entregable 3, punto 3)

**Branch**: `009-seguridad-codigo-ia` | **Date**: 2026-12-15 | **Spec**: [spec.md](spec.md)

## 1. Entidades del proceso (no del dominio)

Estas entidades viven en los artefactos de este spec, en `tests/security/` y
en `evals/seguridad/`; no se agregan a `docs/specs/sdd/domain-model.yaml`
(principio I de la constitución).

```text
VectorAmenaza 1..* ── *1 MatrizExposicion
VectorAmenaza 1..* ── *1 PruebaNegativa
VectorAmenaza 1..1 HallazgoSeguridad (si hubo vulnerabilidad real)
HallazgoSeguridad 1..1 entrada PL-16 (bitácora de prompts)
AuditoriaDependencias 1..* HallazgoSeguridad (si hay CVE/alucinado)
```

### VectorAmenaza

| Atributo | Tipo | Ejemplo |
| :--- | :--- | :--- |
| id | `V1..V4` | `V1` |
| nombre | texto | «Control de acceso roto / escalamiento entre organizaciones» |
| stride | Spoofing/Tampering/Repudiation/Information Disclosure/DoS/Elevation | `Spoofing, Elevation` |
| owasp | `A01:2021`..`A09:2021` | `A01:2021` |
| elementos | lista de endpoints/contextos | `POST /api/v1/convenios`, `MCP registrar_gasto` |
| superficie | referencia concreta de código | `deps.py::obtener_actor` |
| severidad | Crítica/Alta/Media/Baja | `Crítica` |
| control_antes | texto o «ninguno» | «la cabecera manda» |
| control_despues | texto | «membresía + rol contra `identidad.usuarios`» |

Persistencia: `specs/009-seguridad-codigo-ia/threat-model.md` (versionado).

### PruebaNegativa

| Atributo | Tipo | Notas |
| :--- | :--- | :--- |
| id | `tests/security/test_seg_v*.py::test_*` | 20 pruebas |
| vector | `V1..V4` | en nombre de archivo y docstring |
| requisito | `SEG-xx` | marcador `@pytest.mark.seg("SEG-xx")` |
| modo | `real` \| `control_relajado` | `real`: rojo antes del fix; `control_relajado`: doble vulnerable en fixture |
| resultado_esperado | `bloqueado` | 401/403/422/404 controlado, sin fuga |

### HallazgoSeguridad

| Atributo | Tipo |
| :--- | :--- |
| vector | `V1..V4` |
| descripcion | texto (defecto concreto) |
| evidencia_antes | referencia a `evidence/e3/seguridad-antes.md` |
| correccion | referencia al diff/commit en `src/` |
| defecto_ia | entrada PL-16 asociada (SEG-09) |

Hallazgos de esta auditoría: H-1 (membresía usuario↔organización no validada,
`deps.py`), H-2 (rol aceptado por cabecera sin contrastar el registro,
`deps.py`). Ambos del vector V1, generados por IA en el Entregable 2 y
corregidos por el endurecimiento de SEG-08.

### AuditoriaDependencias

| Atributo | Tipo |
| :--- | :--- |
| fecha_corte | ISO (fecha del snapshot o de la corrida pip-audit) |
| modo | `pip-audit` \| `snapshot` \| `no medido` |
| paquetes_verificados | entero (requirements + requirements-dev) |
| alucinados | lista (debe ser vacía) |
| vulnerabilidades | lista (debe ser vacía) |

Persistencia: `evals/seguridad/snapshot-dependencias.json` (insumo) y
`evidence/e3/dependencias-audit.md` (evidencia).

## 2. Cambios en el modelo de dominio del producto

**Ninguno.** El endurecimiento (SEG-08) usa el agregado `Usuario` existente
(IdentidadAuditoria), que ya declara `organizacion_id`, `rol` y `activo`:
validar la membresía y el rol contra el registro no crea agregados, términos
ni invariantes nuevas. La tabla `identidad.usuarios` y sus constraints no
cambian. `docs/specs/sdd/domain-model.yaml` no se modifica.

## 3. Cambios en datos sembrados

Ninguno estructural: el seed ya siembra la Tesorera Demo con
`organizacion_id` y `rol=tesorero` correctos, por lo que la validación de
membresía pasa para la demostración. Los helpers de pruebas de integración
crean organizaciones de prueba; se extienden para sembrar también el usuario
de prueba en su organización (dato de prueba efímero, no un cambio del seed).
