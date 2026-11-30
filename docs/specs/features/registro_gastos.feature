# language: es
Funcionalidad: Registro de gastos
  Como tesorero de una ESAL
  Quiero registrar gastos con soporte, imputarlos a un rubro y confirmarlos
  Para ejecutar el convenio sin sobre-ejecutar ni salirme de la vigencia

  @RF-03 @agg:Gasto @bc:EjecucionGastos
  Escenario: Cargar soporte PDF y crear gasto Propuesto
    Dado que soy usuario de la organización "Fundación Valle de Laboyos"
    Cuando cargo el soporte "factura-materiales.pdf" de 2 MB
    Entonces el soporte queda almacenado con su hash de integridad
    Y se crea un gasto en estado "Propuesto" asociado al soporte
    Y el gasto no afecta el saldo de ningún rubro

  @RF-03 @agg:Gasto @bc:EjecucionGastos
  Escenario: Rechazar soporte que excede 10 MB o tiene formato no permitido
    Dado que soy usuario de la organización "Fundación Valle de Laboyos"
    Cuando intento cargar el soporte "factura-grande.pdf" de 15 MB
    Entonces la carga es rechazada con el error "SOPORTE_INVALIDO"
    Y el mensaje indica que el tamaño máximo es 10 MB y los formatos son PDF, JPG y PNG
    Y no se crea ningún gasto

  @RF-06 @agg:Gasto @agg:Convenio @bc:EjecucionGastos @bc:GestionFondos
  Escenario: Confirmar gasto aceptando la imputación propuesta
    Dado un gasto en estado "Propuesto" por $500.000 con soporte cargado
    Y una propuesta de imputación al convenio "CON-2026-01" y al rubro "MAT" con saldo disponible $6.000.000
    Cuando acepto la propuesta y confirmo el gasto
    Entonces el gasto pasa a estado "Confirmado"
    Y el saldo disponible del rubro "MAT" queda en $5.500.000
    Y el evento GastoConfirmado queda registrado

  @RF-06 @agg:Gasto @agg:Convenio @bc:EjecucionGastos @bc:GestionFondos
  Escenario: Corregir la imputación propuesta y confirmar
    Dado un gasto en estado "Propuesto" por $300.000
    Y una propuesta de imputación al rubro "MAT"
    Cuando cambio la imputación al rubro "TRA" con saldo disponible $4.000.000
    Y confirmo el gasto con la imputación corregida
    Entonces el gasto pasa a estado "Confirmado" imputado al rubro "TRA"
    Y el saldo disponible del rubro "TRA" queda en $3.700.000
    Y el saldo disponible del rubro "MAT" no cambia

  @RF-07 @agg:Convenio @agg:Gasto @bc:GestionFondos @bc:EjecucionGastos
  Escenario: Bloquear la sobre-ejecución de un rubro
    Dado un gasto en estado "Propuesto" por $2.500.000 imputado al rubro "MAT"
    Y el saldo disponible del rubro "MAT" es $2.100.000
    Cuando intento confirmar el gasto
    Entonces la confirmación es rechazada con el error "SOBRE_EJECUCION"
    Y el mensaje indica que el saldo disponible es $2.100.000
    Y el gasto permanece en estado "Propuesto"

  @RF-07 @agg:Convenio @agg:Gasto @bc:GestionFondos @bc:EjecucionGastos
  Escenario: Bloquear gasto cuya fecha del soporte está fuera de vigencia
    Dado un convenio con vigencia del 1 de enero al 31 de diciembre de 2026
    Y un gasto en estado "Propuesto" cuyo soporte tiene fecha 15 de marzo de 2027
    Cuando intento confirmar el gasto imputado a ese convenio
    Entonces la confirmación es rechazada con el error "FUERA_DE_VIGENCIA"
    Y el mensaje indica la vigencia del convenio
    Y el gasto permanece en estado "Propuesto"

  @RF-14 @agg:Gasto @agg:Convenio @bc:EjecucionGastos @bc:GestionFondos
  Escenario: Anular gasto confirmado con motivo y liberar saldo
    Dado un gasto en estado "Confirmado" por $500.000 imputado al rubro "MAT"
    Y el saldo disponible del rubro "MAT" es $5.500.000
    Cuando anulo el gasto con el motivo "soporte duplicado"
    Entonces el gasto pasa a estado "Anulado" y conserva el motivo
    Y el saldo disponible del rubro "MAT" vuelve a $6.000.000
    Y la anulación queda en la bitácora con usuario y fecha

  @RF-14 @agg:Gasto @bc:EjecucionGastos
  Escenario: Un gasto confirmado no se edita, solo se anula
    Dado un gasto en estado "Confirmado" por $500.000
    Cuando intento cambiar su valor a $400.000
    Entonces la operación es rechazada con el error "GASTO_CONFIRMADO_INMUTABLE"
    Y el mensaje indica que un gasto confirmado solo se anula con motivo
    Y el gasto permanece en estado "Confirmado" con su valor original

  @RF-15 @agg:Convenio @agg:Gasto @bc:GestionFondos @bc:EjecucionGastos
  Escenario: Bloquear gasto administrativo que supera el porcentaje pactado
    Dado un convenio por $10.000.000 con límite de gastos administrativos del 10 %
    Y gastos administrativos confirmados por $950.000
    Cuando intento confirmar un gasto administrativo por $100.000
    Entonces la confirmación es rechazada con el error "LIMITE_ADMINISTRATIVO"
    Y el mensaje indica que el límite es $1.000.000 y lo ejecutado es $950.000
    Y el gasto permanece en estado "Propuesto"
