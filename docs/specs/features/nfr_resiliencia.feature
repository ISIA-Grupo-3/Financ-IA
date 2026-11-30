# language: es
Funcionalidad: Resiliencia
  Como responsable técnico de FinancIA
  Quiero que el sistema tolere fallos y concurrencia sin corromper saldos
  Para que la trazabilidad del convenio nunca se pierda

  @NFR-05
  Escenario: Disponibilidad mensual dentro de umbral
    Dado un monitor sintético que verifica el servicio cada 60 segundos
    Cuando reviso la disponibilidad del mes
    Entonces la disponibilidad es al menos 99,5 %
    Y el tiempo de caída acumulado no supera 219 minutos

  @NFR-06
  Escenario: Reintentos y circuit breaker ante fallos del proveedor LLM
    Dado un proveedor LLM simulado que responde 503
    Cuando el asistente intenta extraer un soporte
    Entonces se hacen 3 reintentos con esperas de 1, 2 y 4 segundos
    Y tras 5 fallos en 60 segundos el circuit breaker se abre durante 30 segundos
    Y las llamadas al proveedor se suspenden mientras está abierto

  @NFR-06
  Escenario: Degradación con aviso y registro manual disponible
    Dado el proveedor LLM fuera de servicio
    Cuando el usuario intenta registrar un gasto asistido
    Entonces el usuario ve el aviso de degradación en menos de 1.000 ms
    Y el sistema ofrece el registro manual del gasto como alternativa
    Y ningún dato del usuario se pierde

  @NFR-07
  Escenario: Recuperación ante desastre dentro de RPO y RTO
    Dado un simulacro de restauración desde la última copia de seguridad
    Cuando se restaura el servicio tras una falla total
    Entonces la pérdida de datos no supera 24 horas (RPO)
    Y el servicio vuelve a estar operativo en a lo sumo 4 horas (RTO)

  @NFR-11
  Escenario: Confirmaciones concurrentes no sobre-ejecutan un rubro
    Dado el rubro "MAT" con saldo disponible $1.000.000
    Cuando 50 usuarios confirman al mismo tiempo gastos de $100.000 en el rubro "MAT"
    Entonces exactamente 10 confirmaciones son aceptadas
    Y 40 son rechazadas con el error "SOBRE_EJECUCION"
    Y el saldo disponible final es $0
