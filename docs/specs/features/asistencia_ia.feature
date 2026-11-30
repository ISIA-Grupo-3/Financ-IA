# language: es
Funcionalidad: Asistencia IA para extracción y propuesta de imputación
  Como tesorero de una ESAL
  Quiero que el asistente extraiga los datos del soporte y proponga la imputación
  Para registrar el gasto rápido, pero con mi confirmación final

  @RF-04 @agg:PropuestaExtraccion @bc:AsistenciaIA
  Escenario: Extraer campos del soporte con confianza por campo
    Dado un soporte "factura-materiales.pdf" cargado y legible
    Cuando el asistente procesa el soporte
    Entonces la propuesta de extracción contiene los campos proveedor, NIT, fecha, valor e ítems
    Y cada campo tiene un nivel de confianza entre 0 y 1
    Y la propuesta guarda el modelo y la versión del prompt usados

  @RF-04 @agg:PropuestaExtraccion @bc:AsistenciaIA
  Escenario: Señalar campos de baja confianza para revisión humana
    Dado un soporte con fecha ilegible
    Cuando el asistente procesa el soporte
    Entonces el campo fecha tiene confianza menor a 0,80
    Y la propuesta marca el campo fecha para revisión humana
    Y el campo valor con confianza 0,97 no queda marcado

  @RF-05 @agg:PropuestaExtraccion @agg:Convenio @bc:AsistenciaIA @bc:GestionFondos
  Escenario: Proponer convenio y rubro con saldo resultante
    Dado una propuesta de extracción con valor $500.000
    Y el convenio "CON-2026-01" con el rubro "MAT" y saldo disponible $6.000.000
    Cuando el asistente propone la imputación
    Entonces la propuesta indica el convenio "CON-2026-01" y el rubro "MAT"
    Y la propuesta muestra el saldo resultante de $5.500.000 si se confirma
    Y la propuesta incluye su nivel de confianza

  @RF-05 @agg:PropuestaExtraccion @agg:Convenio @bc:AsistenciaIA @bc:GestionFondos
  Escenario: La propuesta no cambia el saldo hasta la confirmación
    Dado una propuesta de imputación por $500.000 al rubro "MAT" sin confirmar
    Cuando consulto el saldo disponible del rubro "MAT"
    Entonces el saldo disponible sigue siendo $6.000.000
    Y el gasto permanece en estado "Propuesto"
    Y la bitácora registra la propuesta del agente sin efecto contable
