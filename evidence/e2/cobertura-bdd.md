# Cobertura BDD → pytest — FinancIA

> Generado por `skills/bdd-pytest-sync` el 2026-12-07.
> Comando: `.venv/Scripts/python.exe skills/bdd-pytest-sync/scripts/bdd_pytest_sync.py --write`.
> **No editar a mano**: se regenera desde los `.feature` y `tests/`.

## Regla de emparejamiento

Una prueba declara su requisito con `@pytest.mark.rf("RF-xx")` o `@pytest.mark.nfr("NFR-xx")` (decorador o docstring). Para acreditar un escenario concreto, el docstring de la prueba incluye `Escenario: <título exacto del .feature>`. Una prueba sin esa línea solo cuenta como cobertura *por requisito*, no como prueba directa del escenario.

## Totales

| Métrica | Valor |
| :--- | :--- |
| Escenarios | 42 |
| Escenarios Must | 24 |
| Escenarios Must con prueba directa | 24 (100%) |
| Escenarios con prueba directa | 32 |
| Escenarios solo con cobertura por requisito | 2 |
| Escenarios sin ninguna prueba | 8 |
| Pruebas | 113 |
| Pruebas trazadas | 113 |
| Pruebas huérfanas | 0 |
| Requisitos con escenarios | 26 |
| Requisitos con escenarios y sin prueba | 7 |

## Matriz escenario → prueba

| Requisito | Prioridad | Escenario | Archivo:línea | Prueba(s) | Cobertura |
| :--- | :--- | :--- | :--- | :--- | :--- |
| RF-01 | Must | Registrar donante con NIT válido | gestion_fondos.feature:8 | `tests/integration/test_c5_donantes_convenios.py::test_rf01_rf02_alta_y_consulta_de_donante_y_convenio` | directa |
| RF-01 | Must | Rechazar NIT con dígito de verificación inválido | gestion_fondos.feature:15 | `tests/unit/test_rf01_nit.py::test_rf01_nit_con_dv_incorrecto_es_invalido` | directa |
| RF-01 | Must | Rechazar NIT duplicado dentro de la misma organización | gestion_fondos.feature:22 | `tests/integration/test_c5_donantes_convenios.py::test_rf01_nit_duplicado_en_la_organizacion` | directa |
| RF-02 | Must | Registrar convenio con rubros dentro del monto | gestion_fondos.feature:29 | `tests/integration/test_c5_donantes_convenios.py::test_rf01_rf02_alta_y_consulta_de_donante_y_convenio` | directa |
| RF-02 | Must | Rechazar convenio cuya suma de topes supera el monto | gestion_fondos.feature:38 | `tests/integration/test_c5_donantes_convenios.py::test_rf02_suma_de_topes_supera_monto` | directa |
| RF-03 | Must | Cargar soporte PDF y crear gasto Propuesto | registro_gastos.feature:8 | `tests/integration/test_c6_soportes_propuesta.py::test_rf03_soporte_pdf_crea_gasto_propuesto` | directa |
| RF-03 | Must | Rechazar soporte que excede 10 MB o tiene formato no permitido | registro_gastos.feature:16 | `tests/integration/test_c6_soportes_propuesta.py::test_rf03_soporte_mayor_a_10_mb_devuelve_soporte_invalido` | directa |
| RF-04 | Must | Extraer campos del soporte con confianza por campo | asistencia_ia.feature:8 | `tests/unit/test_c6_simulated_llm.py::test_rf04_simulado_es_determinista_y_extrae_cinco_campos` | directa |
| RF-04 | Must | Señalar campos de baja confianza para revisión humana | asistencia_ia.feature:16 | `tests/unit/test_c6_simulated_llm.py::test_rf04_fecha_ilegible_se_marca_para_revision_humana` | directa |
| RF-05 | Must | Proponer convenio y rubro con saldo resultante | asistencia_ia.feature:24 | `tests/integration/test_c6_soportes_propuesta.py::test_rf04_rf05_propuesta_con_saldo_resultante_sin_confirmar` | directa |
| RF-05 | Must | La propuesta no cambia el saldo hasta la confirmación | asistencia_ia.feature:33 | `tests/integration/test_c6_soportes_propuesta.py::test_rf04_rf05_propuesta_con_saldo_resultante_sin_confirmar` | directa |
| RF-06 | Must | Confirmar gasto aceptando la imputación propuesta | registro_gastos.feature:24 | `tests/integration/test_c5_confirmacion.py::test_rf06_flujo_feliz_de_confirmacion` | directa |
| RF-06 | Must | Corregir la imputación propuesta y confirmar | registro_gastos.feature:33 | `tests/integration/test_c5_confirmacion.py::test_rf06_confirmacion_corrige_convenio_y_rubro` | directa |
| RF-07 | Must | Bloquear la sobre-ejecución de un rubro | registro_gastos.feature:43 | `tests/integration/test_c5_invariantes.py::test_rf07_sobre_ejecucion_revierte_y_devuelve_409` | directa |
| RF-07 | Must | Bloquear gasto cuya fecha del soporte está fuera de vigencia | registro_gastos.feature:52 | `tests/integration/test_c5_invariantes.py::test_rf07_fecha_fuera_de_vigencia_devuelve_422` | directa |
| RF-08 | Must | Responder consulta normativa con citas verificables | asesoria_normativa.feature:8 | `tests/integration/test_c7_endpoint.py::test_c7_endpoint_json_por_defecto_con_cita` | directa |
| RF-08 | Must | Toda respuesta Fundamentada incluye al menos una cita | asesoria_normativa.feature:16 | `tests/integration/test_c7_rag.py::test_c7_diez_preguntas_dentro_del_corpus_con_cita` | directa |
| RF-09 | Must | Declarar sin fundamento cuando el corpus no cubre la pregunta | asesoria_normativa.feature:23 | `tests/integration/test_c7_endpoint.py::test_c7_endpoint_sin_fundamento_no_cita` | directa |
| RF-10 | Should | Las citas conservan la versión del corpus que las originó | asesoria_normativa.feature:30 | `tests/integration/test_c7_versionado.py::test_c7_cita_conserva_version_tras_reingesta` | directa |
| RF-11 | Must | Generar informe de ejecución por convenio y fecha de corte | rendicion_cuentas.feature:8 | `tests/integration/test_c8_informes.py::test_rf11_informe_total_lineas_saldos_y_pdf_inmutable` | directa |
| RF-11 | Must | Un informe emitido es inmutable | rendicion_cuentas.feature:17 | `tests/unit/test_rf11_informe.py::test_rf11_total_es_la_suma_de_lineas_y_el_informe_es_inmutable` | directa |
| RF-12 | Must | Exponer las cinco herramientas MCP | mcp_auditoria.feature:8 | `tests/contract/test_c8_mcp_tools.py::test_rf12_exactamente_cinco_herramientas_y_esquemas` | directa |
| RF-12 | Must | Las herramientas MCP heredan los invariantes de la API | mcp_auditoria.feature:15 | `tests/contract/test_c8_mcp_tools.py::test_rf12_registrar_gasto_hereda_sobre_ejecucion` | directa |
| RF-13 | Must | Auditar quién, cuándo y qué cambió | mcp_auditoria.feature:24 | `tests/integration/test_c5_auditoria_isolation.py::test_rf13_confirmacion_deja_registro_de_quien_cuando_y_que_cambio` | directa |
| RF-13 | Must | Auditar la propuesta del agente | mcp_auditoria.feature:31 | `tests/integration/test_c5_auditoria_isolation.py::test_rf13_auditoria_incluye_la_propuesta_del_agente` | directa |
| RF-14 | Should | Anular gasto confirmado con motivo y liberar saldo | registro_gastos.feature:61 | `tests/unit/test_rf14_anulacion.py::test_rf14_anulacion_con_motivo_libera_saldo` | directa |
| RF-14 | Should | Un gasto confirmado no se edita, solo se anula | registro_gastos.feature:70 | `tests/unit/test_rf14_anulacion.py::test_rf14_gasto_confirmado_no_se_edita` | directa |
| RF-15 | Should | Bloquear gasto administrativo que supera el porcentaje pactado | registro_gastos.feature:78 | `tests/integration/test_c5_invariantes.py::test_rf15_limite_administrativo_superado_devuelve_422` | directa |
| NFR-01 | — | Latencia de la API dentro de umbral a 20 RPS | nfr_rendimiento.feature:8 | — | sin prueba |
| NFR-02 | — | Latencia del asistente dentro de umbral a 2 RPS | nfr_rendimiento.feature:15 | — | sin prueba |
| NFR-03 | — | Latencia de extracción dentro de umbral | nfr_rendimiento.feature:23 | — | sin prueba |
| NFR-04 | — | Throughput combinado con tasa de error acotada | nfr_rendimiento.feature:30 | — | sin prueba |
| NFR-05 | — | Disponibilidad mensual dentro de umbral | nfr_resiliencia.feature:8 | `tests/test_smoke.py::test_nfr05_health_proceso_vivo` (req)<br>`tests/test_smoke.py::test_nfr05_ready_postgresql_y_pgvector` (req)<br>`tests/test_smoke.py::test_nfr05_problem_details_en_ruta_inexistente` (req) | por requisito |
| NFR-06 | — | Reintentos y circuit breaker ante fallos del proveedor LLM | nfr_resiliencia.feature:15 | `tests/resilience/test_nfr06_llm.py::test_nfr06_reintentos_1_2_4_y_apertura_del_circuito` | directa |
| NFR-06 | — | Degradación con aviso y registro manual disponible | nfr_resiliencia.feature:23 | `tests/integration/test_c6_soportes_propuesta.py::test_nfr06_api_avisa_menos_de_1s_con_circuito_abierto`<br>`tests/unit/test_c8_flujo.py::test_nfr06_flujo_degrada_sin_llm_y_no_bloquea_registro_manual` | directa |
| NFR-07 | — | Recuperación ante desastre dentro de RPO y RTO | nfr_resiliencia.feature:31 | — | sin prueba |
| NFR-08 | — | Exactitud de extracción sobre soportes etiquetados | nfr_calidad_ia.feature:8 | — | sin prueba |
| NFR-09 | — | Fundamentación del RAG en preguntas de referencia | nfr_calidad_ia.feature:15 | — | sin prueba |
| NFR-09 | — | Sin fundamento en preguntas fuera del corpus | nfr_calidad_ia.feature:22 | — | sin prueba |
| NFR-10 | — | Aislamiento de datos entre organizaciones | nfr_seguridad.feature:8 | `tests/integration/test_c5_auditoria_isolation.py::test_nfr10_una_organizacion_no_ve_datos_de_otra` | directa |
| NFR-10 | — | Cifrado en tránsito y en reposo | nfr_seguridad.feature:15 | `tests/contract/test_c8_mcp_tools.py::test_nfr10_mcp_no_importa_orm_ni_contextos_de_negocio` (req)<br>`tests/integration/test_c5_auditoria_isolation.py::test_nfr10_una_organizacion_no_ve_datos_de_otra` (req)<br>`tests/integration/test_c5_auditoria_isolation.py::test_nfr10_sin_cabeceras_devuelve_401` (req)<br>`tests/integration/test_c5_auditoria_isolation.py::test_nfr10_agente_no_puede_confirmar` (req) | por requisito |
| NFR-11 | — | Confirmaciones concurrentes no sobre-ejecutan un rubro | nfr_resiliencia.feature:38 | `tests/concurrency/test_nfr11_confirmaciones.py::test_nfr11_50_confirmaciones_dejan_exactamente_10_aceptadas` | directa |

## Escenarios Must sin prueba directa

Ninguno.

## Pruebas huérfanas (sin requisito válido)

Ninguna.

## Requisitos con escenarios pero sin prueba

- NFR-08
- NFR-09
- NFR-01
- NFR-02
- NFR-03
- NFR-04
- NFR-07

## Referencias de escenario inválidas

Ninguna.
