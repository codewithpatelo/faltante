# Prerregistro de la corrida de test del proceso emprendedor (escrito el 2/12/2026, antes de correrla)

**Pregunta.** ¿Descomponer el trabajo (leer a cada persona, agrupar, armar el lienzo de propuesta
de valor y proponer productos sobre el lienzo) deja más hipótesis de importación verificadas que
pedirle lo mismo al modelo en un solo prompt?

**Brazos.** Los dos proponen con el mismo modelo (DeepSeek Flash) y leen las mismas voces y el
mismo mercado. Programa: `harness/emprender.py` (un workflow: pasos separados, guardrails y
herramientas). Baseline: el modelo con un solo prompt (`de_una.md`), en una sola llamada y
razonando: se le da el objetivo, los mismos datos que lee el programa (las voces de los 136
productos y lo que se ofrece en sus búsquedas, unos 500 mil tokens), el proceso del programa
descripto en el prompt y la misma salida. No tiene los datos de 1688 ni las reseñas, que el programa
busca con herramientas: los estima. Lo que responde es su resultado final. Las hipótesis de los dos
se miden con los mismos datos (`harness/converger.py`), con los mismos jueces
(competidores: Claude Haiku; fotos: Claude Sonnet), la misma búsqueda por imagen en 1688 y los
mismos umbrales.

**Datos.** escala_test: 136 productos ancla de 71 búsquedas, apartados por hash antes de leerlos.
Las tarjetas por persona son las que el paso A (sin cambios) ya había leído. Declaración: el
programa anterior corrió sobre test el 16/11 y se vieron sus resultados, no las voces; el proceso
nuevo (lienzo, 1688, chequeos de importador) se iteró solo en dev y nunca corrió en test.

**Sistema congelado.** El commit en el que se lanza. Se corre una sola vez.

**Medidas, en este orden.**
1. Hipótesis (productos que pasan los seis chequeos, reseñas incluidas) cada 100 productos
   propuestos, programa contra baseline. Las reseñas se leen de los 5 primeros líderes de cada
   producto que llega al final, en los dos brazos.
2. Hipótesis válidas según Patricio y Darío, cada uno por separado, a ciegas y con los dos brazos
   mezclados: ¿la publicación de Mercado Libre y la oferta de 1688 son el mismo producto, y son lo
   propuesto? Vale la que los dos marcan que sí; se informa también el acuerdo entre ellos. En dev,
   1 de 3 lo era.
3. Dónde muere cada producto (chequeo y motivo), por brazo.
4. Costo en USD y tiempo.

**Regla.** El programa aporta frente al baseline si deja más hipótesis válidas (medida 2) y su tasa
(medida 1) es mayor. Se informa la prueba exacta de Fisher unilateral con α = 0,05.

**Lo que esta corrida no puede mostrar.** En dev pasaron 3 de 254 productos (1,2 %): con conteos
así la prueba casi no tiene potencia, y una diferencia chica no será significativa. La demanda del
problema suma los líderes de todos los productos del grupo; el baseline propone de a un producto,
así que ese chequeo le es algo más exigente. Los jueces acuerdan con una persona en 9 de 11 y 10 de
15 casos: por eso la medida 2 es humana y se hace al final, con las hipótesis de los dos brazos.

**Enmienda (2/12, antes de ver ningún resultado).** La primera versión del prompt del baseline le
listaba los seis criterios del programa; Patricio marcó que eso no es un prompt de una sola pasada
como el que sugirió la cátedra. Se canceló esa corrida sin mirarla y el prompt quedó en input y
output, sin criterios.

**Enmienda (2/12, antes de ver ningún resultado).** La medida 2 la hacen Patricio y Darío, no
Patricio solo.

**Enmienda (2/12, antes de ver ningún resultado).** El baseline pasó de un prompt por producto
ancla a un único prompt para toda la partición, con el proceso del programa descripto adentro, como
indicó Patricio: es la comparación de la materia entre un modelo con un prompt y un workflow que
rinden el mismo examen. Las corridas anteriores del baseline se cancelaron sin mirar su salida.
La medida 1 se cuenta sobre hipótesis entregadas por cada brazo, no cada 100 productos: el baseline
entrega solo las que él considera que pasan.

## Resultado (2/12/2026)

| | Entregan | Pasan el embudo | Tasa | Costo |
|---|---|---|---|---|
| Programa | 224 productos | 9 | 4,0 % | USD 10,16 (DeepSeek 0,97; Claude 6,41; Apify 2,78) |
| Baseline de un solo prompt | 6 hipótesis | 1 | 16,7 % | USD 0,53 más Apify |

Medida 1: la tasa del programa es menor (Fisher unilateral a favor del programa, p = 0,98;
bilateral, p = 0,24). Por la regla, el programa no aporta frente al baseline en tasa; deja más
hipótesis en número (9 contra 1). Medida 2: pendiente, `validacion.json` (10 hipótesis mezcladas;
la clave está en `validacion_clave.json`). Medida 3: programa, 120 por saturación, 15 por proveedor,
77 por rentabilidad, 3 sin vendedor local; baseline, 3 por rentabilidad, 1 por saturación, 1 por
demanda. Medida 4: en la tabla; proponer llevó 13 minutos al programa (con las personas ya leídas)
y 2 al baseline.

**Desvíos del prerregistro, declarados.** La primera corrida del programa se canceló a los 11
minutos por una falla del paso que guarda el resultado y se relanzó sin cambios en el programa.
Se agregó una variable para anular el piso de demanda y medir la sensibilidad: sin el piso, el
baseline queda igual (su sexto producto cae por rentabilidad) y el programa no cambia. Patricio
conoció cuál es la hipótesis del baseline antes de validar: el ciego vale solo para Darío.

**Enmienda posterior a ver los resultados (2/12/2026, declarada).** Se retira la tasa por propuesta
como criterio. Compara candidatos sin filtrar (programa) con la selección final de otro sistema
(baseline), y en un embudo diseñado para descartar casi todo no mide la calidad de lo que sale. La
comparación queda en el número de hipótesis válidas (medida 2) y su costo. Las cifras de tasa siguen
arriba, sin cambios.

**Medida principal, definida por Patricio después de ver los resultados (2/12/2026, declarada).**
Valor de las oportunidades descubiertas, en pesos y ajustado por riesgo (suma de ganancia esperada
del primer lote por probabilidad de superar el margen de referencia), contra el costo de
descubrirlas. Programa: $15.712.277 por USD 10,16 (DeepSeek 0,97, Claude Haiku 0,55, Claude Sonnet
5,86, Apify 2,78). Baseline: $165.194 por USD 0,59 (DeepSeek 0,18, Claude Haiku 0,01, Claude
Sonnet 0,29, Apify 0,11). Dólar oficial venta $1.645. No incluye el costo de leer las personas de
test, hecho antes con la versión anterior del paso A. El valor se apoya en el modelo de costos del
programa y en la validación humana pendiente.


## Repeticiones para el test estadístico (escrito el 2/12/2026, antes de correrlas)

**Por qué.** Con una corrida por brazo la diferencia de valor por peso (940 contra 170) es
descriptiva: no hay variabilidad para testear.

**Qué se corre.** Programa: 3 corridas más de la parte que propone (lienzo, productos y
restricciones; las personas ya leídas no cambian), corridas 2 a 4. Baseline de un solo prompt: 10
corridas más, 2 a 11. La corrida de hoy es la 1 de cada brazo. Cada corrida pasa por el mismo
embudo, con los mismos jueces, umbrales y dólar de la corrida 1 ($1.645).

**Semillas.** Los modelos por API no aceptan semilla: la variación entre corridas es el muestreo
del modelo. La semilla controla el orden en que se presentan los datos dentro de cada prompt (el
contenido no cambia) y el test de permutación. Semilla madre: los primeros 8 bytes del SHA-256 de
este archivo hasta el párrafo anterior a este título. Semilla de cada corrida: los primeros 8 bytes
del SHA-256 de «madre:brazo:corrida» (`harness/semillas.py`); son reproducibles e independientes
entre sí.

**Medida.** Por corrida, valor de las oportunidades ajustado por riesgo (suma de ganancia esperada
del primer lote por probabilidad de superar el margen) dividido por el costo de descubrirlas, ambos
en pesos.

**Test.** Permutación unilateral (programa mayor que baseline) sobre la diferencia de medias del
valor por peso, 100.000 permutaciones con la semilla madre, α = 0,05. Se informa también la
mediana de cada brazo. Si una corrida no deja ninguna hipótesis, su valor es 0 y cuenta.

## Resultado de las repeticiones (2/12/2026)

Valor por peso (valor ajustado por riesgo / costo de descubrirlo, en pesos), por corrida.
Programa: 939,7; 240,5; 173,4; 260,0 (media 403,4; mediana 250,3). Un solo prompt: 169,9; 0; 0; 0;
−421,4; −617,1; 0; 0; 0; 0; −535,0 (media −127,6; mediana 0). Permutación unilateral: p = 0,0007,
el mínimo posible con 4 contra 11 corridas (1/1.365). La corrida 10 del baseline devolvió JSON
inválido y cuenta como 0, como estaba previsto. Una búsqueda de Mercado Libre de la corrida 3 del
programa no se pudo capturar y su producto quedó sin juzgar. El costo de Apify de cinco capturas
llegó en 0 porque Apify lo contabiliza después; la diferencia con lo que registra su API (USD
0,40) se repartió entre ellas por cantidad de fotos (`repeticiones.py`). Detalle por corrida en
`repeticiones.json`.

**Enmienda (2/12, antes de ver ninguna respuesta).** La validación humana pasa de dos preguntas por
hipótesis a una: «¿lo propuesto, la publicación de Mercado Libre y las ofertas de 1688 son todos el
mismo producto?». Es la conjunción que la medida 2 ya pedía; las dos preguntas separadas se prestaban
a interpretaciones distintas entre Patricio y Darío.

## Medida 2 (3/12/2026)

Patricio y Darío validaron por separado y a ciegas las 28 hipótesis de test (24 del programa, 4 del
baseline), mezcladas, con la pregunta única de la enmienda: si lo propuesto, la publicación de
Mercado Libre y las ofertas de 1688 son el mismo producto. Una hipótesis vale si los dos marcan que
sí. Coincidieron en 25 de 28. Programa: 21 válidas (Darío marcó que no en H9, H16 y H26; Patricio,
no sé en H26). Baseline: 4 válidas. Con solo las validadas, el valor por peso queda en 327 (mediana
250) contra −128 (mediana 0), p = 0,0007 (`medida2.py`, `medida2.json`). Patricio conocía de
antemano la hipótesis del baseline de la primera corrida.
