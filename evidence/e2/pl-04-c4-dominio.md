# Evidencia E2 — PL-04: modelo de dominio y persistencia DDD (C4)

- **Fecha:** 2026-12-07
- **Autor:** Equipo FinancIA (sesión asistida por IA)
- **Modelo:** DeepSeek V4.1 Flash 1017
- **Alcance:** seis bounded contexts con `domain/application/infrastructure`;
  objetos de valor, agregados con invariantes INV-xxx, modelos SQLAlchemy 2
  async, puertos y adaptadores, seed y pruebas unitarias/integración.
- **Fuente de verdad:** constitución v1.1.0, `docs/specs/sdd/domain-model.yaml`,
  `docs/specs/sdd/requirements.yaml`,
  `specs/007-prototipo-financia/{plan.md,data-model.md,contracts/,tasks.md}` y
  `docs/e2/DECISIONES.md` (AD-01..AD-06).
- **Revisión humana:** el responsable del repositorio revisa este diff y esta
  evidencia antes de integrar la rama. La sesión no declara aprobación humana
  que no haya ocurrido.

## 1. Qué se generó

| Contexto | Dominio | Application | Infrastructure |
| :--- | :--- | :--- | :--- |
| GestionFondos | `Convenio`, `Rubro`, `Donante`, `NIT`, `Dinero`, `PeriodoVigencia` con INV-CON-01..04 e INV-DON-01 | `ports.py` (`DonanteRepository`, `ConvenioRepository`) | `models.py` (`fondos.donantes`, `convenios`, `rubros`) y `repositories.py` con bloqueo optimista |
| EjecucionGastos | `Gasto`, `EstadoGasto`, `Imputacion`, `DocumentoSoporte`, `Proveedor`, eventos `GastoConfirmado`/`GastoAnulado` con INV-GAS-01..02 | `ports.py` (`GastoRepository`, `SoporteRepository`, `RubroResolver`) | `models.py` (`ejecucion.gastos`, `soportes`), `repositories.py`, `rubro_resolver.py` |
| AsistenciaIA | `PropuestaExtraccion`, `CampoExtraido`, `Confianza` con INV-PRO-01 | `ports.py` | `models.py` (`asistencia.*`), `repositories.py` |
| AsesoriaNormativa | `ConsultaNormativa`, `Cita`, `DocumentoFuente`, `Fragmento`, `EstadoRespuesta`, regla estricta > 0,75 con INV-NOR-01 e INV-DOC-01 | `ports.py` | `models.py` (`normativa.*`, `vector(768)` y HNSW), `repositories.py` |
| RendicionCuentas | `InformeEjecucion`, `LineaInforme` con INV-INF-01 | `ports.py` | `models.py` (`rendicion.*`), `repositories.py` |
| IdentidadAuditoria | `Organizacion`, `Usuario`, `RegistroAuditoria` con INV-AUD-01 | `ports.py` | `models.py` (`identidad.*`), `repositories.py` con solo anexado |

Además: shared kernel (`Dinero`, `NIT`, errores, ids), metadatos SQLAlchemy 2,
creación de esquemas, tablas técnicas `shared.*`, `scripts/seed.py` y pruebas.

No se modificaron `docs/specs/sdd/*.yaml` ni `docs/specs/features/*.feature`.

## 2. Comandos ejecutados y salida real

### 2.1 `pytest -q`

```text
...........................................                              [100%]
=============================== warnings summary ===============================
.venv\Lib\site-packages\fastapi\testclient.py:1
  C:\Users\laura\OneDrive\Datos adjuntos\Documentos\Diego\Financ-IA\.venv\Lib\site-packages\fastapi\testclient.py:1: StarletteDeprecationWarning: Using `httpx` with `starlette.testclient` is deprecated; install `httpx2` instead.
    from starlette.testclient import TestClient as TestClient  # noqa

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
43 passed, 1 warning in 3.10s
```

Cobertura de las pruebas exigidas por C4:

| Caso | Prueba |
| :--- | :--- |
| NIT válido e inválido | `tests/unit/test_rf01_nit.py` |
| Dinero negativo | `tests/unit/test_rf02_dinero.py` |
| Suma de topes mayor al monto | `tests/unit/test_rf02_convenio.py` |
| Sobre-ejecución | `tests/unit/test_rf02_convenio.py` |
| Fuera de vigencia y bordes | `tests/unit/test_rf02_convenio.py` |
| Límite administrativo al 10 % | `tests/unit/test_rf02_convenio.py` |
| Confirmación exige soporte e imputación | `tests/unit/test_rf06_gasto.py` |
| Anulación con motivo libera saldo | `tests/unit/test_rf14_anulacion.py` |
| Conflicto de versión | `tests/integration/test_rf01_nfr11_persistencia.py` |
| NIT único por organización | `tests/integration/test_rf01_nfr11_persistencia.py` |
| Umbral RAG estricto 0,75 | `tests/unit/test_rf09_umbral.py` |
| Confianza 0..1 e inmutabilidad de la Propuesta | `tests/unit/test_rf04_confianza.py` |
| Total del Informe e inmutabilidad | `tests/unit/test_rf11_informe.py` |
| Bitácora de solo anexado | `tests/unit/test_rf13_auditoria.py` |

### 2.2 `ruff check src tests scripts`

```text
All checks passed!
```

### 2.3 `python scripts/seed.py`

```text
Seed C4 aplicado:
  organizacion_id: 11111111-1111-1111-1111-111111111111
  donantes: 2
  convenios: 2
  rubros: 4
  gastos: 1
```

### 2.4 `psql -c "\dt"`

```text
                   List of relations
   Schema   |         Name          | Type  |  Owner
------------+-----------------------+-------+----------
 asistencia | propuesta_campos      | table | financia
 asistencia | propuestas_extraccion | table | financia
 ejecucion  | gastos                | table | financia
 ejecucion  | soportes              | table | financia
 fondos     | convenios             | table | financia
 fondos     | donantes              | table | financia
 fondos     | rubros                | table | financia
 identidad  | organizaciones        | table | financia
 identidad  | registros_auditoria   | table | financia
 identidad  | usuarios              | table | financia
 normativa  | citas                 | table | financia
 normativa  | consultas_normativas  | table | financia
 normativa  | documentos_fuente     | table | financia
 normativa  | fragmentos            | table | financia
 rendicion  | informes_ejecucion    | table | financia
 rendicion  | lineas_informe        | table | financia
 shared     | eventos_consumidos    | table | financia
 shared     | idempotency_keys      | table | financia
 shared     | outbox_eventos        | table | financia
(19 rows)
```

Comando real:
`docker compose exec -T -e PGOPTIONS="-c search_path=identidad,fondos,ejecucion,asistencia,normativa,rendicion,shared,public" db psql -U financia -d financia -c "\dt"`

### 2.5 Saldos después del seed

```text
 donantes | convenios | rubros | gastos_confirmados | organizaciones
----------+-----------+--------+--------------------+----------------
        2 |         2 |      4 |                  1 |              1

            nombre            | vigencia_inicio | vigencia_fin | codigo |    tope     |  ejecutado  |    saldo
------------------------------+-----------------+--------------+--------+-------------+-------------+-------------
 Convenio Cooperación Vencido | 2024-01-01      | 2024-12-31   | CAP    | 25000000.00 |        0.00 | 25000000.00
 Convenio Cooperación Vencido | 2024-01-01      | 2024-12-31   | MAT    | 25000000.00 |        0.00 | 25000000.00
 Convenio Semilla 2026        | 2026-01-01      | 2026-12-31   | MAT    | 60000000.00 |  1500000.00 | 58500000.00
 Convenio Semilla 2026        | 2026-01-01      | 2026-12-31   | TRA    | 40000000.00 |        0.00 | 40000000.00
(4 rows)
```

### 2.6 `rtm-audit --write`

```text
Requisitos: 15 RF + 11 NFR | Escenarios: 42 en 10 archivos | Cobertura: 100% | Filas RTM: 42
Errores: 0
RTM regenerada: docs/specs/rtm.csv y docs/specs/rtm.md
```

## 3. Decisiones de implementación y ambigüedades resueltas

1. **Firma de `Convenio.registrar_ejecucion`:** la misión la enuncia como
   `(rubro, valor)`, pero INV-CON-03 exige comparar la fecha del Soporte con la
   vigencia. Se añadió `fecha_soporte: date` como parámetro obligatorio y
   `es_administrativo: bool` para INV-CON-04. No se creó ninguna regla nueva.
2. **NIT 900.123.456-6:** solo valida con los pesos 3, 7, 13, 17, 19, 23, 29,
   37 y 41 aplicados de izquierda a derecha; se implementó así y se probó. El
   segundo NIT del seed, 800.197.268-9, también valida.
3. **Anulación entre agregados:** `Gasto.anular` no muta `Convenio` (agregados
   distintos y contextos distintos). Emite `GastoAnulado` y el caso de uso llama
   `Convenio.liberar_ejecucion`; la prueba unitaria demuestra que el saldo se
   restituye.
4. **Índice de Rubro:** data-model declara UK `(convenio_id, codigo)`; se
   materializó la UK y además el índice compuesto `ix_rubros_convenio_codigo`
   `(convenio_id, codigo)` pedido por la misión.
5. **Imputación vs. referencia física:** `Imputacion` conserva
   `convenioId + código`, como el domain-model; para persistir y reconstruir la
   Imputación se añadió el puerto `RubroResolver` y su adaptador de lectura.
6. **Bloqueo optimista:** la versión la incrementa el repositorio al persistir
   (`UPDATE ... WHERE version = :version`). Un `rowcount` de 0 lanza
   `CONFLICTO_CONCURRENCIA`; la prueba con dos sesiones lo verifica.
7. **Esquema físico:** `create_all` no crea esquemas; `crear_esquema` crea
   `identidad`, `fondos`, `ejecucion`, `asistencia`, `normativa`, `rendicion` y
   `shared`, además de `vector`. Las migraciones Alembic quedan como tarea
   pendiente (T005/T024).

## 4. Resultado de la revisión

- **Dominio:** PASS. Objetos de valor y agregados con validación propia e
  invariantes nominadas en docstrings.
- **Persistencia:** PASS. 19 tablas, tipos y restricciones de `data-model.md`;
  `organizacion_id` en las tablas de negocio; `Numeric(14,2)`; UK de NIT;
  índice de Rubro; `version` en Convenio.
- **Fronteras:** PASS. Puertos en `application`, adaptadores en
  `infrastructure`; ningún router importa infraestructura de contexto.
- **Seed:** PASS. Una ESAL, dos Donantes, dos Convenios (vigente y vencido),
  cuatro Rubros, un Gasto Confirmado y saldos coherentes.
- **Pruebas:** PASS. 43/43, incluidas las ocho verificaciones exigidas.
- **Riesgo abierto:** `create_all` es aceptable para el prototipo, pero la
  migración Alembic inicial y los triggers de inmutabilidad de
  `data-model.md §13` deben implementarse antes de producción.
