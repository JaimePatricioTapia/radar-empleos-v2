# Motor de afinidad curricular y aprendizaje progresivo

## Objetivo

Evaluar la compatibilidad demostrable entre cada oferta y el CV activo, reducir llamadas innecesarias a Gemini y aprender de las decisiones del usuario sin confundir afinidad profesional con preferencias personales.

## Diseño en dos puntuaciones independientes

1. **Afinidad CV (0–100):** mide correspondencia curricular mediante evidencia del CV y análisis de requisitos de la oferta.
2. **Preferencia aprendida (0–100):** aprende patrones de cargos que el usuario postuló o descartó. Sólo ordena oportunidades; nunca crea competencias ni modifica el puntaje de afinidad CV.

La prioridad personal combina ambas con ponderación conservadora: 90% afinidad CV y 10% preferencia aprendida. Mientras no existan al menos tres decisiones, el aprendizaje permanece inactivo.

## Evaluación curricular

El motor local detecta competencias requeridas en el aviso mediante la taxonomía versionada de competencias y las contrasta con competencias que tienen evidencia en los fragmentos del CV.

| Dimensión | Peso |
|---|---:|
| Función y cargo | 30 |
| Responsabilidades | 25 |
| Dominio de industria | 15 |
| Competencias técnicas | 15 |
| Seniority respaldado | 10 |
| Ubicación y modalidad | 5 |

El sector minero no sustituye evidencia de experiencia. La falta de información no se interpreta como cumplimiento. El sistema no inventa años, niveles ni certificaciones.

## Uso de Gemini y presupuesto

- La recuperación de evidencia de la búsqueda automática usa los embeddings ya almacenados y RPC de pgvector; no vuelve a generar un embedding de consulta por oferta.
- La evaluación local se ejecuta primero y no consume llamadas de generación Gemini.
- Si la afinidad local es inferior a 35, se guarda una evaluación provisional explicable y no se llama a Gemini.
- Si la afinidad local alcanza 35, Gemini realiza el análisis profundo de requisitos y evidencia.
- La afinidad final de una evaluación Gemini combina 75% evaluación generativa y 25% evaluación local.
- El presupuesto diario contabiliza llamadas de generación Gemini, no evaluaciones exclusivamente locales.
- Se conserva la caché por oferta y versión del CV. Cambiar el CV crea un contexto de evaluación distinto.

## Aprendizaje por decisiones

Se reutiliza el estado de ciclo de vida existente:
- POSTULADO: señal positiva de interés.
- DESCARTADO: señal negativa de interés.
- Otros estados: no entrenan el perfil.

No se agregan tablas ni se ejecutan migraciones. La nota opcional de decisión queda en el JSON de metadatos de la oferta, junto con la etiqueta y fecha cuando se registra desde la interfaz. El aprendizaje es por usuario y utiliza exclusivamente sus ofertas e historial bajo RLS.

## Transparencia y controles

- Se muestra la afinidad CV separada del aprendizaje de preferencias.
- Las evaluaciones locales se identifican como provisionales.
- El umbral de recomendación de 85% se conserva; las ofertas bajo el umbral siguen visibles para revisión.
- Las decisiones del usuario no se convierten en verdades sobre sus competencias.
- La evaluación puede ser revisada y corregida manualmente; el historial de estados existente sigue siendo la fuente de señales.
- El motor no toca Radar 1 ni modifica el esquema de Supabase.

## Limitaciones de la primera versión

- La taxonomía detecta sólo competencias y sinónimos declarados en el código; términos nuevos pueden requerir ampliación.
- La preferencia aprendida se basa en cargos y estados; no es un modelo estadístico entrenado ni una predicción de contratación.
- El umbral local 35 es una compuerta conservadora para evitar generación en candidatos con evidencia curricular inicial muy baja. Debe calibrarse con ejemplos revisados por el usuario.
- La combinación 75/25 es una regla inicial, no una probabilidad de éxito.
