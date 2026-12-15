# Comando

```bash
/home/juan-david/Code/2026-II/ISIA/proyecto/.venv/bin/python scripts/assistant_latency.py --mode simulado --samples 20 --json-out /home/juan-david/Code/2026-II/ISIA/proyecto/evidence/e3/nfr-e3-asistente.json --md-out /home/juan-david/Code/2026-II/ISIA/proyecto/evidence/e3/nfr-e3-asistente.md
```

# Salida (exit 0, 3.82 s)

```text
 léxica deliberada.' organizacion_id=11111111-1111-1111-1111-111111111111 pregunta_len=70
2026-12-15 13:59:35 [warning  ] rag_degradado                  componente=embedding motivo='EmbeddingError: EMBEDDING_MODE=simulated: recuperación léxica deliberada.'
2026-12-15 13:59:35 [info     ] consulta_normativa             citas=0 consulta_id=42b81e88-b678-46f5-a2ae-6d29d43e8f0c degradado_lexico=True estado_respuesta=SinFundamento latencia_generacion_ms=0.0 latencia_recuperacion_ms=16.66 mejor_puntaje=0.6667 motivo_degradacion='EmbeddingError: EMBEDDING_MODE=simulated: recuperación léxica deliberada.' organizacion_id=11111111-1111-1111-1111-111111111111 pregunta_len=48
2026-12-15 13:59:36 [warning  ] rag_degradado                  componente=embedding motivo='EmbeddingError: EMBEDDING_MODE=simulated: recuperación léxica deliberada.'
2026-12-15 13:59:36 [info     ] consulta_normativa             citas=0 consulta_id=3459c9c4-f075-42f3-9769-23c861db9465 degradado_lexico=True estado_respuesta=SinFundamento latencia_generacion_ms=0.0 latencia_recuperacion_ms=32.1 mejor_puntaje=0.3333 motivo_degradacion='EmbeddingError: EMBEDDING_MODE=simulated: recuperación léxica deliberada.' organizacion_id=11111111-1111-1111-1111-111111111111 pregunta_len=79
2026-12-15 13:59:36 [warning  ] rag_degradado                  componente=embedding motivo='EmbeddingError: EMBEDDING_MODE=simulated: recuperación léxica deliberada.'
2026-12-15 13:59:36 [info     ] consulta_normativa             citas=0 consulta_id=e373ef73-cf41-46e0-8410-e77dfb499ab7 degradado_lexico=True estado_respuesta=SinFundamento latencia_generacion_ms=0.0 latencia_recuperacion_ms=3.8 mejor_puntaje=0.6000 motivo_degradacion='EmbeddingError: EMBEDDING_MODE=simulated: recuperación léxica deliberada.' organizacion_id=11111111-1111-1111-1111-111111111111 pregunta_len=69
2026-12-15 13:59:36 [warning  ] rag_degradado                  componente=embedding motivo='EmbeddingError: EMBEDDING_MODE=simulated: recuperación léxica deliberada.'
2026-12-15 13:59:36 [info     ] consulta_normativa             citas=0 consulta_id=61767361-6701-4749-acf1-d1fe93a072ab degradado_lexico=True estado_respuesta=SinFundamento latencia_generacion_ms=0.0 latencia_recuperacion_ms=17.09 mejor_puntaje=0.0000 motivo_degradacion='EmbeddingError: EMBEDDING_MODE=simulated: recuperación léxica deliberada.' organizacion_id=11111111-1111-1111-1111-111111111111 pregunta_len=42
2026-12-15 13:59:36 [warning  ] rag_degradado                  componente=embedding motivo='EmbeddingError: EMBEDDING_MODE=simulated: recuperación léxica deliberada.'
2026-12-15 13:59:36 [info     ] consulta_normativa             citas=0 consulta_id=571d2c6b-0239-454c-9f29-21214d41e0bf degradado_lexico=True estado_respuesta=SinFundamento latencia_generacion_ms=0.0 latencia_recuperacion_ms=19.9 mejor_puntaje=0.2000 motivo_degradacion='EmbeddingError: EMBEDDING_MODE=simulated: recuperación léxica deliberada.' organizacion_id=11111111-1111-1111-1111-111111111111 pregunta_len=64
2026-12-15 13:59:36 [warning  ] rag_degradado                  componente=embedding motivo='EmbeddingError: EMBEDDING_MODE=simulated: recuperación léxica deliberada.'
2026-12-15 13:59:36 [info     ] consulta_normativa             citas=0 consulta_id=26b860fc-79e9-4a5a-96de-26f361dc4e66 degradado_lexico=True estado_respuesta=SinFundamento latencia_generacion_ms=0.0 latencia_recuperacion_ms=5.03 mejor_puntaje=0.2000 motivo_degradacion='EmbeddingError: EMBEDDING_MODE=simulated: recuperación léxica deliberada.' organizacion_id=11111111-1111-1111-1111-111111111111 pregunta_len=55
2026-12-15 13:59:36 [warning  ] rag_degradado                  componente=embedding motivo='EmbeddingError: EMBEDDING_MODE=simulated: recuperación léxica deliberada.'
2026-12-15 13:59:36 [info     ] consulta_normativa             citas=0 consulta_id=b1676dd3-08ec-4ced-b863-d063be0d6bca degradado_lexico=True estado_respuesta=SinFundamento latencia_generacion_ms=0.0 latencia_recuperacion_ms=4.47 mejor_puntaje=0.2000 motivo_degradacion='EmbeddingError: EMBEDDING_MODE=simulated: recuperación léxica deliberada.' organizacion_id=11111111-1111-1111-1111-111111111111 pregunta_len=58
2026-12-15 13:59:36 [warning  ] rag_degradado                  componente=embedding motivo='EmbeddingError: EMBEDDING_MODE=simulated: recuperación léxica deliberada.'
2026-12-15 13:59:36 [info     ] consulta_normativa             citas=1 consulta_id=d7c8e5cd-c8e5-49bc-8a47-641ceb537332 degradado_lexico=True estado_respuesta=Fundamentada latencia_generacion_ms=0.01 latencia_recuperacion_ms=3.98 mejor_puntaje=1.0000 motivo_degradacion='EmbeddingError: EMBEDDING_MODE=simulated: recuperación léxica deliberada.' organizacion_id=11111111-1111-1111-1111-111111111111 pregunta_len=98
2026-12-15 13:59:36 [warning  ] rag_degradado                  componente=embedding motivo='EmbeddingError: EMBEDDING_MODE=simulated: recuperación léxica deliberada.'
2026-12-15 13:59:36 [info     ] consulta_normativa             citas=1 consulta_id=3471678d-2ed4-4282-b07f-5681dc1121cd degradado_lexico=True estado_respuesta=Fundamentada latencia_generacion_ms=0.01 latencia_recuperacion_ms=4.83 mejor_puntaje=1.0000 motivo_degradacion='EmbeddingError: EMBEDDING_MODE=simulated: recuperación léxica deliberada.' organizacion_id=11111111-1111-1111-1111-111111111111 pregunta_len=161
2026-12-15 13:59:37 [warning  ] rag_degradado                  componente=embedding motivo='EmbeddingError: EMBEDDING_MODE=simulated: recuperación léxica deliberada.'
2026-12-15 13:59:37 [info     ] consulta_normativa             citas=0 consulta_id=3957214d-e370-4f58-b057-b44fbbd7c65f degradado_lexico=True estado_respuesta=SinFundamento latencia_generacion_ms=0.0 latencia_recuperacion_ms=4.68 mejor_puntaje=0.7500 motivo_degradacion='EmbeddingError: EMBEDDING_MODE=simulated: recuperación léxica deliberada.' organizacion_id=11111111-1111-1111-1111-111111111111 pregunta_len=104
2026-12-15 13:59:37 [warning  ] rag_degradado                  componente=embedding motivo='EmbeddingError: EMBEDDING_MODE=simulated: recuperación léxica deliberada.'
2026-12-15 13:59:37 [info     ] consulta_normativa             citas=1 consulta_id=9204aa3c-ee54-46eb-9693-c15f502090d6 degradado_lexico=True estado_respuesta=Fundamentada latencia_generacion_ms=0.04 latencia_recuperacion_ms=18.03 mejor_puntaje=1.0000 motivo_degradacion='EmbeddingError: EMBEDDING_MODE=simulated: recuperación léxica deliberada.' organizacion_id=11111111-1111-1111-1111-111111111111 pregunta_len=49
2026-12-15 13:59:37 [warning  ] rag_degradado                  componente=embedding motivo='EmbeddingError: EMBEDDING_MODE=simulated: recuperación léxica deliberada.'
2026-12-15 13:59:37 [info     ] consulta_normativa             citas=0 consulta_id=1e229867-f742-47ad-96ef-426a8ba0d896 degradado_lexico=True estado_respuesta=SinFundamento latencia_generacion_ms=0.0 latencia_recuperacion_ms=17.46 mejor_puntaje=0.2000 motivo_degradacion='EmbeddingError: EMBEDDING_MODE=simulated: recuperación léxica deliberada.' organizacion_id=11111111-1111-1111-1111-111111111111 pregunta_len=54
2026-12-15 13:59:37 [warning  ] rag_degradado                  componente=embedding motivo='EmbeddingError: EMBEDDING_MODE=simulated: recuperación léxica deliberada.'
2026-12-15 13:59:37 [info     ] consulta_normativa             citas=0 consulta_id=3ecf24a7-be28-46da-ae3a-906d42887272 degradado_lexico=True estado_respuesta=SinFundamento latencia_generacion_ms=0.0 latencia_recuperacion_ms=17.44 mejor_puntaje=0.7143 motivo_degradacion='EmbeddingError: EMBEDDING_MODE=simulated: recuperación léxica deliberada.' organizacion_id=11111111-1111-1111-1111-111111111111 pregunta_len=103
[
  {
    "modo": "simulado",
    "muestras": 20,
    "p95TotalMs": 45.73,
    "p99TotalMs": 93.8,
    "erroresLlm": 0,
    "degradadosLexicos": 20,
    "evaluacion": {
      "muestrasSuficientes": true,
      "p95Cumple6000": true,
      "p99Cumple10000": true,
      "sinErroresLlm": true,
      "primerTokenMedido": false
    }
  }
]

```
