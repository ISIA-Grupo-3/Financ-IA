# language: es
Funcionalidad: Asesoría normativa con RAG
  Como representante legal de una ESAL
  Quiero consultar la norma aplicable con citas verificables
  Para cumplir el Régimen Tributario Especial sin depender de memoria

  @RF-08 @agg:ConsultaNormativa @bc:AsesoriaNormativa
  Escenario: Responder consulta normativa con citas verificables
    Dado el corpus normativo cargado con el Estatuto Tributario
    Cuando pregunto "¿Cuándo debo actualizar el registro web de mi ESAL?"
    Entonces la respuesta tiene estado "Fundamentada"
    Y la respuesta incluye al menos una cita con documento, artículo y fragmento
    Y la cita señala el artículo 364-5 del Estatuto Tributario

  @RF-08 @agg:ConsultaNormativa @bc:AsesoriaNormativa
  Escenario: Toda respuesta Fundamentada incluye al menos una cita
    Dado el corpus normativo cargado
    Cuando hago 30 consultas sobre el Régimen Tributario Especial
    Entonces cada respuesta en estado "Fundamentada" contiene al menos una cita
    Y cada cita referencia un fragmento existente del corpus

  @RF-09 @agg:ConsultaNormativa @bc:AsesoriaNormativa
  Escenario: Declarar sin fundamento cuando el corpus no cubre la pregunta
    Cuando pregunto "¿Qué tarifa de ICA aplica en Cartagena para ESAL?"
    Y ningún fragmento supera el umbral de relevancia de 0,75
    Entonces la respuesta tiene estado "SinFundamento"
    Y la respuesta no contiene ninguna conclusión normativa

  @RF-10 @agg:DocumentoFuente @agg:ConsultaNormativa @bc:AsesoriaNormativa
  Escenario: Las citas conservan la versión del corpus que las originó
    Dado una cita emitida contra la versión 2026.1 del corpus normativo
    Cuando el corpus se actualiza a la versión 2026.2
    Entonces la cita existente sigue referenciando la versión 2026.1
    Y una nueva consulta sobre el mismo tema cita la versión 2026.2
    Y ambas versiones siguen disponibles para consulta
