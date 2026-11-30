# language: es
Funcionalidad: Rendición de cuentas al donante
  Como coordinador de una ESAL
  Quiero generar el informe de ejecución por convenio y fecha de corte
  Para rendir cuentas al donante sin armar el informe a mano

  @RF-11 @agg:InformeEjecucion @bc:RendicionCuentas
  Escenario: Generar informe de ejecución por convenio y fecha de corte
    Dado el convenio "CON-2026-01" con 12 gastos confirmados y 1 anulado
    Cuando genero el informe de ejecución con fecha de corte 30 de junio de 2026
    Entonces el informe se genera en PDF
    Y el informe lista los gastos confirmados con sus soportes
    Y el total del informe es la suma de sus líneas
    Y el informe muestra los saldos por rubro a la fecha de corte

  @RF-11 @agg:InformeEjecucion @bc:RendicionCuentas
  Escenario: Un informe emitido es inmutable
    Dado un informe de ejecución emitido con fecha de corte 30 de junio de 2026
    Cuando se confirma un nuevo gasto el 15 de julio de 2026
    Entonces el informe emitido no cambia
    Y el nuevo gasto solo aparece en un informe con fecha de corte posterior
