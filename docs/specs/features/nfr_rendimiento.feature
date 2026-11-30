# language: es
Funcionalidad: Rendimiento
  Como responsable técnico de FinancIA
  Quiero umbrales de latencia y throughput cuantitativos
  Para que la herramienta sea usable en el pico esperado del piloto

  @NFR-01
  Escenario: Latencia de la API dentro de umbral a 20 RPS
    Dado 20 RPS sostenidos durante 10 minutos en la API
    Cuando mido la latencia de las operaciones de negocio
    Entonces el percentil 95 es a lo sumo 300 ms
    Y el percentil 99 es a lo sumo 800 ms

  @NFR-02
  Escenario: Latencia del asistente dentro de umbral a 2 RPS
    Dado 2 RPS con preguntas de referencia al asistente
    Cuando mido la latencia de las respuestas
    Entonces el percentil 95 es a lo sumo 6.000 ms
    Y el percentil 99 es a lo sumo 10.000 ms
    Y el percentil 95 del primer token es a lo sumo 2.000 ms

  @NFR-03
  Escenario: Latencia de extracción dentro de umbral
    Dado un set de 50 soportes de hasta 10 MB
    Cuando el asistente extrae los campos de cada soporte
    Entonces el percentil 95 de la extracción es a lo sumo 12.000 ms
    Y el percentil 99 es a lo sumo 20.000 ms

  @NFR-04
  Escenario: Throughput combinado con tasa de error acotada
    Dado 20 RPS en la API y 2 RPS en el asistente en paralelo durante 10 minutos
    Cuando finaliza la prueba de carga
    Entonces la tasa de errores 5xx es a lo sumo 0,5 %
    Y ninguna operación de negocio se pierde
