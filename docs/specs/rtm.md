# Matriz de trazabilidad (RTM) — FinancIA

> Generada automáticamente por `.claude/skills/rtm-audit` (`--write`)
> desde las etiquetas de `docs/specs/features/*.feature`.
> **No editar a mano** (regla A9).

## Resumen por archivo

| Archivo .feature | Requisitos | Escenarios |
| :--- | :--- | :--- |
| asesoria_normativa | RF-08, RF-09, RF-10 | 4 |
| asistencia_ia | RF-04, RF-05 | 4 |
| gestion_fondos | RF-01, RF-02 | 5 |
| mcp_auditoria | RF-12, RF-13 | 4 |
| nfr_calidad_ia | NFR-08, NFR-09 | 3 |
| nfr_rendimiento | NFR-01, NFR-02, NFR-03, NFR-04 | 4 |
| nfr_resiliencia | NFR-05, NFR-06, NFR-07, NFR-11 | 5 |
| nfr_seguridad | NFR-10 | 2 |
| registro_gastos | RF-03, RF-06, RF-07, RF-14, RF-15 | 9 |
| rendicion_cuentas | RF-11 | 2 |

## Cobertura por requisito

| Requisito | Descripción | Prioridad/Métrica | Escenarios |
| :--- | :--- | :--- | :--- |
| RF-01 | Registrar donante con NIT válido y único por organización | Must | 3 |
| RF-02 | Registrar convenio con rubros y topes que no superen el monto del convenio | Must | 2 |
| RF-03 | Cargar soporte PDF/JPG/PNG de hasta 10 MB y crear gasto Propuesto | Must | 2 |
| RF-04 | Extraer proveedor, NIT, fecha, valor e ítems con confianza por campo | Must | 2 |
| RF-05 | Proponer convenio y rubro con saldo resultante, sin confirmar | Must | 2 |
| RF-06 | Aceptar o corregir y confirmar el gasto (confirmación humana) | Must | 2 |
| RF-07 | Rechazar sobre-ejecución y gastos fuera de vigencia | Must | 2 |
| RF-08 | Responder consultas normativas con RAG y citas verificables | Must | 2 |
| RF-09 | Responder "Sin fundamento" si nada supera el umbral de relevancia | Must | 1 |
| RF-10 | Versionar el corpus normativo; las citas conservan su versión | Should | 1 |
| RF-11 | Generar informe de ejecución por convenio y fecha de corte (PDF) | Must | 2 |
| RF-12 | Exponer 5 herramientas MCP con los mismos permisos e invariantes que la API | Must | 2 |
| RF-13 | Auditar quién, cuándo y qué cambió, incluida la propuesta del agente | Must | 2 |
| RF-14 | Anular un gasto confirmado con motivo y liberar saldo | Should | 2 |
| RF-15 | Limitar gastos administrativos al porcentaje pactado (10 % por defecto) | Should | 1 |
| NFR-01 | Latencia API | P95 ≤ 300 ms, P99 ≤ 800 ms | 1 |
| NFR-02 | Latencia asistente | P95 ≤ 6.000 ms, P99 ≤ 10.000 ms; primer token P95 ≤ 2.000 ms | 1 |
| NFR-03 | Latencia extracción | P95 ≤ 12.000 ms, P99 ≤ 20.000 ms | 1 |
| NFR-04 | Throughput | 20 RPS API + 2 RPS asistente; 5xx ≤ 0,5 % | 1 |
| NFR-05 | Disponibilidad | ≥ 99,5 % mensual (≤ 219 min de caída) | 1 |
| NFR-06 | Tolerancia a fallos LLM | 3 reintentos (1, 2, 4 s); circuit breaker tras 5 fallos en 60 s, abierto 30 s; aviso ≤ 1.000 ms; registro manual disponible | 2 |
| NFR-07 | Recuperación | RPO ≤ 24 h, RTO ≤ 4 h | 1 |
| NFR-08 | Exactitud de extracción | ≥ 90 % de campos; ≥ 95 % en NIT y valor | 1 |
| NFR-09 | Fundamentación RAG | ≥ 85 % correctas con cita; 100 % de Fundamentadas con cita; ≥ 90 % Sin fundamento fuera de corpus | 2 |
| NFR-10 | Seguridad y aislamiento | 0 fugas en 100 pruebas entre organizaciones; TLS ≥ 1.2; AES-256 en reposo | 2 |
| NFR-11 | Consistencia concurrente | 0 sobre-ejecuciones con 50 confirmaciones simultáneas | 1 |

## Detalle (requisito → escenario)

| Requisito | Escenario | Archivo | Agregados | Contextos |
| :--- | :--- | :--- | :--- | :--- |
| RF-01 | Rechazar NIT con dígito de verificación inválido | gestion_fondos.feature | Donante | GestionFondos |
| RF-01 | Rechazar NIT duplicado dentro de la misma organización | gestion_fondos.feature | Donante | GestionFondos |
| RF-01 | Registrar donante con NIT válido | gestion_fondos.feature | Donante | GestionFondos |
| NFR-01 | Latencia de la API dentro de umbral a 20 RPS | nfr_rendimiento.feature | — | — |
| RF-02 | Rechazar convenio cuya suma de topes supera el monto | gestion_fondos.feature | Convenio | GestionFondos |
| RF-02 | Registrar convenio con rubros dentro del monto | gestion_fondos.feature | Convenio | GestionFondos |
| NFR-02 | Latencia del asistente dentro de umbral a 2 RPS | nfr_rendimiento.feature | — | — |
| NFR-03 | Latencia de extracción dentro de umbral | nfr_rendimiento.feature | — | — |
| RF-03 | Cargar soporte PDF y crear gasto Propuesto | registro_gastos.feature | Gasto | EjecucionGastos |
| RF-03 | Rechazar soporte que excede 10 MB o tiene formato no permitido | registro_gastos.feature | Gasto | EjecucionGastos |
| RF-04 | Extraer campos del soporte con confianza por campo | asistencia_ia.feature | PropuestaExtraccion | AsistenciaIA |
| RF-04 | Señalar campos de baja confianza para revisión humana | asistencia_ia.feature | PropuestaExtraccion | AsistenciaIA |
| NFR-04 | Throughput combinado con tasa de error acotada | nfr_rendimiento.feature | — | — |
| RF-05 | La propuesta no cambia el saldo hasta la confirmación | asistencia_ia.feature | PropuestaExtraccion; Convenio | AsistenciaIA; GestionFondos |
| RF-05 | Proponer convenio y rubro con saldo resultante | asistencia_ia.feature | PropuestaExtraccion; Convenio | AsistenciaIA; GestionFondos |
| NFR-05 | Disponibilidad mensual dentro de umbral | nfr_resiliencia.feature | — | — |
| NFR-06 | Degradación con aviso y registro manual disponible | nfr_resiliencia.feature | — | — |
| NFR-06 | Reintentos y circuit breaker ante fallos del proveedor LLM | nfr_resiliencia.feature | — | — |
| RF-06 | Confirmar gasto aceptando la imputación propuesta | registro_gastos.feature | Gasto; Convenio | EjecucionGastos; GestionFondos |
| RF-06 | Corregir la imputación propuesta y confirmar | registro_gastos.feature | Gasto; Convenio | EjecucionGastos; GestionFondos |
| NFR-07 | Recuperación ante desastre dentro de RPO y RTO | nfr_resiliencia.feature | — | — |
| RF-07 | Bloquear gasto cuya fecha del soporte está fuera de vigencia | registro_gastos.feature | Convenio; Gasto | GestionFondos; EjecucionGastos |
| RF-07 | Bloquear la sobre-ejecución de un rubro | registro_gastos.feature | Convenio; Gasto | GestionFondos; EjecucionGastos |
| RF-08 | Responder consulta normativa con citas verificables | asesoria_normativa.feature | ConsultaNormativa | AsesoriaNormativa |
| RF-08 | Toda respuesta Fundamentada incluye al menos una cita | asesoria_normativa.feature | ConsultaNormativa | AsesoriaNormativa |
| NFR-08 | Exactitud de extracción sobre soportes etiquetados | nfr_calidad_ia.feature | — | — |
| RF-09 | Declarar sin fundamento cuando el corpus no cubre la pregunta | asesoria_normativa.feature | ConsultaNormativa | AsesoriaNormativa |
| NFR-09 | Fundamentación del RAG en preguntas de referencia | nfr_calidad_ia.feature | — | — |
| NFR-09 | Sin fundamento en preguntas fuera del corpus | nfr_calidad_ia.feature | — | — |
| RF-10 | Las citas conservan la versión del corpus que las originó | asesoria_normativa.feature | DocumentoFuente; ConsultaNormativa | AsesoriaNormativa |
| NFR-10 | Aislamiento de datos entre organizaciones | nfr_seguridad.feature | — | — |
| NFR-10 | Cifrado en tránsito y en reposo | nfr_seguridad.feature | — | — |
| NFR-11 | Confirmaciones concurrentes no sobre-ejecutan un rubro | nfr_resiliencia.feature | — | — |
| RF-11 | Generar informe de ejecución por convenio y fecha de corte | rendicion_cuentas.feature | InformeEjecucion | RendicionCuentas |
| RF-11 | Un informe emitido es inmutable | rendicion_cuentas.feature | InformeEjecucion | RendicionCuentas |
| RF-12 | Exponer las cinco herramientas MCP | mcp_auditoria.feature | Gasto; Convenio; InformeEjecucion; ConsultaNormativa | EjecucionGastos; GestionFondos; RendicionCuentas; AsesoriaNormativa |
| RF-12 | Las herramientas MCP heredan los invariantes de la API | mcp_auditoria.feature | Gasto; Convenio | EjecucionGastos; GestionFondos |
| RF-13 | Auditar la propuesta del agente | mcp_auditoria.feature | RegistroAuditoria | IdentidadAuditoria |
| RF-13 | Auditar quién, cuándo y qué cambió | mcp_auditoria.feature | RegistroAuditoria | IdentidadAuditoria |
| RF-14 | Anular gasto confirmado con motivo y liberar saldo | registro_gastos.feature | Gasto; Convenio | EjecucionGastos; GestionFondos |
| RF-14 | Un gasto confirmado no se edita, solo se anula | registro_gastos.feature | Gasto | EjecucionGastos |
| RF-15 | Bloquear gasto administrativo que supera el porcentaje pactado | registro_gastos.feature | Convenio; Gasto | GestionFondos; EjecucionGastos |
