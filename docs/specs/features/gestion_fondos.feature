# language: es
Funcionalidad: Gestión de fondos
  Como tesorero de una ESAL
  Quiero registrar donantes y convenios con rubros y topes
  Para garantizar que cada peso del donante se usa en lo pactado

  @RF-01 @agg:Donante @bc:GestionFondos
  Escenario: Registrar donante con NIT válido
    Dado que soy usuario de la organización "Fundación Valle de Laboyos"
    Cuando registro el donante "Fundación Esperanza" con NIT "900123456-3"
    Entonces el donante queda registrado con estado activo
    Y el donante es visible solo dentro de mi organización

  @RF-01 @agg:Donante @bc:GestionFondos
  Escenario: Rechazar NIT con dígito de verificación inválido
    Dado que soy usuario de la organización "Fundación Valle de Laboyos"
    Cuando registro el donante "Fundación Esperanza" con NIT "900123456-7"
    Entonces el registro es rechazado con el error "NIT_INVALIDO"
    Y el mensaje indica que el dígito de verificación no corresponde al cálculo módulo 11

  @RF-01 @agg:Donante @bc:GestionFondos
  Escenario: Rechazar NIT duplicado dentro de la misma organización
    Dado que la organización "Fundación Valle de Laboyos" ya tiene registrado al donante con NIT "900123456-3"
    Cuando intento registrar otro donante con el NIT "900123456-3"
    Entonces el registro es rechazado con el error "NIT_DUPLICADO"
    Y el donante existente permanece sin cambios

  @RF-02 @agg:Convenio @bc:GestionFondos
  Escenario: Registrar convenio con rubros dentro del monto
    Dado el donante "Fundación Esperanza" registrado en mi organización
    Cuando registro un convenio por $10.000.000 con vigencia del 1 de enero al 31 de diciembre de 2026
    Y defino el rubro "MAT" con tope $6.000.000 y el rubro "TRA" con tope $4.000.000
    Entonces el convenio queda registrado con sus rubros y topes
    Y la suma de los topes es $10.000.000, igual al monto del convenio
    Y el saldo disponible de cada rubro es igual a su tope

  @RF-02 @agg:Convenio @bc:GestionFondos
  Escenario: Rechazar convenio cuya suma de topes supera el monto
    Dado el donante "Fundación Esperanza" registrado en mi organización
    Cuando intento registrar un convenio por $10.000.000
    Y defino el rubro "MAT" con tope $7.000.000 y el rubro "TRA" con tope $5.000.000
    Entonces el registro es rechazado con el error "TOPES_EXCEDEN_MONTO"
    Y el mensaje indica que la suma de topes ($12.000.000) supera el monto ($10.000.000)
    Y ningún convenio ni rubro queda registrado
