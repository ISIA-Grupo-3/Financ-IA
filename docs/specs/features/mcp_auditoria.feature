# language: es
Funcionalidad: Herramientas MCP y auditoría
  Como integrador de clientes MCP
  Quiero que las herramientas MCP compartan permisos e invariantes con la API
  Para operar el negocio desde cualquier cliente sin romper las reglas

  @RF-12 @agg:Gasto @agg:Convenio @agg:InformeEjecucion @agg:ConsultaNormativa @bc:EjecucionGastos @bc:GestionFondos @bc:RendicionCuentas @bc:AsesoriaNormativa
  Escenario: Exponer las cinco herramientas MCP
    Dado un cliente MCP autenticado con permisos de tesorero
    Cuando lista las herramientas disponibles
    Entonces el cliente ve registrar_gasto, consultar_saldo_rubro, listar_gastos, generar_informe y buscar_normativa
    Y cada herramienta exige autenticación con el tenant de la organización

  @RF-12 @agg:Gasto @agg:Convenio @bc:EjecucionGastos @bc:GestionFondos
  Escenario: Las herramientas MCP heredan los invariantes de la API
    Dado un cliente MCP autenticado
    Y un gasto por $2.500.000 imputado al rubro "MAT" con saldo disponible $2.100.000
    Cuando el cliente invoca registrar_gasto para confirmar el gasto
    Entonces la herramienta rechaza la operación con el error "SOBRE_EJECUCION"
    Y el saldo disponible del rubro "MAT" no cambia
    Y el resultado es idéntico al de llamar la API directamente

  @RF-13 @agg:RegistroAuditoria @bc:IdentidadAuditoria
  Escenario: Auditar quién, cuándo y qué cambió
    Dado el usuario "tesorero@fundacion.org" de la organización "Fundación Valle de Laboyos"
    Cuando el usuario confirma un gasto por $500.000
    Entonces la bitácora registra el usuario, la fecha y la acción de confirmación
    Y la bitácora es de solo anexado: el registro no se puede modificar ni borrar

  @RF-13 @agg:RegistroAuditoria @bc:IdentidadAuditoria
  Escenario: Auditar la propuesta del agente
    Dado un soporte procesado por el asistente
    Cuando el asistente emite una propuesta de imputación por $500.000 al rubro "MAT"
    Entonces la bitácora registra la propuesta del agente con su nivel de confianza
    Y la bitácora indica que la propuesta no tiene efecto hasta confirmación humana
    Y al confirmar el usuario, la bitácora enlaza la confirmación con la propuesta original
