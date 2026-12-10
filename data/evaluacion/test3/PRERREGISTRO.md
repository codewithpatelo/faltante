# Prerregistro de las corridas de test del agente ReAct (escrito el 10/12/2026, antes de correrlas)

**Pregunta.** Si el modelo decide en cada vuelta qué consultar y cuándo entregar, ¿descubre más o
menos valor por peso gastado que el Workflow, que sigue un camino fijado en código? La pregunta
quedó abierta en la sección 7 del informe y en la lámina 17. No hay una dirección esperada: los
pilotos en dev no alcanzan para predecirla.

**Brazos.** El agente ReAct (`harness/react.py`) se compara con las corridas de test ya hechas de
los otros dos brazos (`data/evaluacion/test2/repeticiones.json`): el Workflow (4 corridas) y el
One-Shot (11 corridas). No se vuelven a correr. El ReAct usa el mismo modelo (DeepSeek Flash), el
mismo objetivo, proceso y salida que el One-Shot (`de_una.md`), los mismos 4 skills que el Workflow
y las mismas herramientas de afuera (Mercado Libre con sus reseñas, 1688 por imagen y tipo de
cambio). Lee las voces crudas con herramientas, no en el prompt. Ninguna herramienta juzga: lo que
entrega pasa por los mismos filtros (`harness/converger.py`), los mismos jueces (competidores:
Claude Haiku; mismo producto: Claude Sonnet), la misma búsqueda por imagen en 1688 y los mismos
umbrales.

**Datos.** escala_test: 136 productos ancla de 71 búsquedas, apartados por hash. Nadie del equipo
miró sus voces mientras se escribía o iteraba el agente.

**Sistema congelado.** El commit en el que se lanza la corrida 1. Los topes por corrida son los de
arriba de `harness/react.py`: 80 vueltas, USD 8 de modelo, 240 fotos de 1688 y 450 mil tokens de
contexto. Al llegar a un tope el agente tiene 2 vueltas para entregar.

**Corridas.** 8 corridas, de la 1 a la 8, lanzadas desde GitHub Actions (workflow `llm`, tarea
`react`, partición `escala_test`). Desde la corrida 2, las búsquedas se le muestran en otro orden,
con la semilla de `harness/semillas.py` (la misma semilla madre de test2, brazo «react»). El
contenido no cambia. Los modelos por API no aceptan semilla: la variación entre corridas es el
muestreo del modelo.

**Medición de cada corrida.** Las búsquedas de Mercado Libre que proponga y que no estén capturadas
se capturan a mano, con `scripts/captura/captura_ml.js`, apenas termina la corrida. Después corren,
con la partición de esa corrida (`escala_test_react`, `escala_test_react_r2`, …): `emparejar`,
`proveedores`, `emparejar` otra vez y los filtros. Una búsqueda que no se pueda capturar deja su
producto sin juzgar y se declara.

**Medida.** La de test2, por corrida: valor de las oportunidades ajustado por riesgo (suma de la
ganancia esperada del primer lote por la probabilidad de superar el margen de referencia) dividido
por el costo de descubrirlas, ambos en pesos, con el dólar de test2 ($1.645). El costo suma el
modelo del agente, los dos jueces de Claude y Apify. Si Apify anota 0, se toma lo que registra su
API para esa corrida, como en `repeticiones.py`. Una corrida que no entrega, que entrega una lista
vacía o que termina por un error vale 0 y cuenta.

**Test.** Dos pruebas de permutación bilaterales sobre la diferencia de medias del valor por peso,
con 100.000 permutaciones y la semilla madre: ReAct contra Workflow (la principal) y ReAct contra
One-Shot. Se corrigen por Holm con α = 0,05. Se informan también las medianas.

**Medidas secundarias.**
1. Hipótesis válidas según Patricio y Darío, cada uno por separado y a ciegas, con la pregunta única
   de test2: ¿lo propuesto, la publicación de Mercado Libre y las ofertas de 1688 son el mismo
   producto? Se recalcula el valor por peso contando solo las válidas.
2. Dónde muere cada producto (chequeo y motivo).
3. Cómo trabajó el agente: vueltas, llamadas a cada herramienta, cuántas voces leyó y cómo terminó.
4. Costo en USD y tiempo.

**Lo que estas corridas no pueden mostrar.**
- Las corridas del Workflow y del One-Shot son del 2/12 y las del ReAct, posteriores. El mercado de
  Mercado Libre y de 1688 que miden los filtros cambió en el medio. Las búsquedas que repitan una ya
  capturada usan la captura vieja.
- La validación humana no puede mezclar los brazos a ciegas: los del Workflow y el One-Shot ya se
  validaron. Se validan solo las del ReAct, sin saber de qué corrida es cada una.
- En dev pasó 1 de 11 hipótesis en 4 pilotos: si en test pasa igual, muchas corridas valdrán 0 y la
  prueba tendrá poca potencia.

**Lo que se vio antes de escribir esto, declarado.**
- El agente se diseñó después de ver los resultados de test2.
- Los 4 pilotos en dev (`BITACORA.md`, 10/12): el primero mostró un error en la búsqueda en 1688 sin
  foto, que se corrigió antes de los otros tres. Después de los pilotos no se cambió el agente.
- Las capturas de Mercado Libre de dev y de test no tienen fotos de los líderes. El agente solo
  puede buscar en 1688 durante la corrida las búsquedas que tienen foto; lo demás lo verifican los
  filtros después, como en el Workflow.

**Presupuesto.** En dev, una corrida costó entre USD 0,27 y 0,87 con jueces y Apify. Las 8 corridas
deberían costar menos de USD 10, dentro del presupuesto del experimento (unos USD 100).

## Resultado (10/12/2026)

Las 8 corridas entregaron: 19 hipótesis en total, de 1 a 4 por corrida, en 9 a 11 vueltas y por USD
0,23 a 0,35 de modelo cada una. Pasó los filtros 1: el collar elastizado para gato con porta
localizador de la corrida 1 (margen 5,8 %, $114.553 ajustado por riesgo). Las otras 18 cayeron: 11 por
saturación, 1 por demanda, 3 porque ninguna oferta de 1688 era el mismo producto y 3 por margen
(−8 %, −12 % y −36 %). Se capturaron a mano todas las búsquedas propuestas (17), sin faltantes.

| | Corridas | Valor por peso (media) | Mediana | Diferencia con el ReAct | p bilateral | Con Holm |
|---|---|---|---|---|---|---|
| ReAct | 8 | 8,9 | 0 | | | |
| Workflow | 4 | 403,4 | 250,3 | el ReAct, 394,5 menos | 0,0022 | distinto |
| One-Shot | 11 | −127,6 | 0 | el ReAct, 136,5 más | 0,19 | no distinto |

Valor por peso del ReAct por corrida: 70,9; 0; 0; 0; 0; 0; 0; 0. Costo por corrida, con jueces y
Apify: USD 0,35 a 0,98 (USD 5,21 en total). Apify anotó 0 en seis capturas; se tomó lo que registra
su API después de la hora de lanzamiento (`costo_apify.json`), repartido por fotos. Detalle en
`resultado.json`.

Por la regla, el ReAct descubre menos valor por peso que el Workflow, y no se distingue del One-Shot.
La medida secundaria 1 (validación humana de la hipótesis que pasó) está pendiente.
