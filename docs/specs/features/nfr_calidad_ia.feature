# language: es
Funcionalidad: Calidad de la asistencia IA
  Como responsable técnico de FinancIA
  Quiero medir la exactitud de la extracción y la fundamentación del RAG
  Para confiar en la asistencia sin quitar la confirmación humana

  @NFR-08
  Escenario: Exactitud de extracción sobre soportes etiquetados
    Dado un set de 50 soportes etiquetados manualmente
    Cuando el asistente extrae los campos de cada soporte
    Entonces al menos 90 % de los campos se extraen correctamente
    Y al menos 95 % de los campos NIT y valor son correctos

  @NFR-09
  Escenario: Fundamentación del RAG en preguntas de referencia
    Dado 30 preguntas de referencia dentro del corpus
    Cuando el asistente responde cada pregunta
    Entonces al menos 85 % de las respuestas son correctas y con cita
    Y 100 % de las respuestas en estado "Fundamentada" tienen al menos una cita

  @NFR-09
  Escenario: Sin fundamento en preguntas fuera del corpus
    Dado 10 preguntas de referencia fuera del corpus
    Cuando el asistente responde cada pregunta
    Entonces al menos 90 % de las respuestas tienen estado "SinFundamento"
    Y ninguna respuesta SinFundamento contiene conclusión normativa
