# Faltante: detección automatizada de desfasajes de importación

TP integrador de IA Agéntica, Maestría en Explotación de Datos (UBA), 2026. Grupo 3.

Los compradores escriben cada día en Mercado Libre qué querían lograr y por qué no lo lograron.
Esa señal puede indicar qué conviene importar. Faltante la lee con modelos
de lenguaje, agrupa a las personas por el problema que comparten, propone qué traer de China y
somete cada propuesta a los seis chequeos que haría un importador experimentado, con datos reales de Mercado Libre y
1688. Comparamos dos variantes: el Patrón Workflow encadena diez pasos con guardrails, herramientas
y jueces independientes; el Patrón One-Shot le da al mismo modelo un único prompt que describe el
mismo proceso. En 4 corridas sobre la partición de test, el Workflow dejó entre 3 y 9 hipótesis
verificadas por corrida y 403 pesos de oportunidad ajustada por riesgo por cada peso gastado en
descubrirlas; el One-Shot, en 11 corridas, dejó 4 hipótesis en total y valor negativo (p = 0,0007).

[![Demo del Patrón Workflow](docs/demo.gif)](demo/faltante_demo.mp4)

*Demo del Patrón Workflow sobre un grupo de la corrida 1 de test ([video](demo/faltante_demo.mp4)).*

## 1. Problema y usuario

La función empresarial detecta huecos en el mercado. La información para detectarlos la
producimos los consumidores todo el tiempo, pero es dispersa, desestructurada y cambiante.

Buscamos *desfasajes*: un grupo cuyo problema la oferta local deja sin resolver, resuelve a medias
o resuelve mal, y un producto fabricado en China que lo resuelve con margen. Nubimetrics o Jungle Scout
miden cuánto se vende y cuánta competencia hay, no qué necesidad está mal atendida ni para quién.
El usuario es el importador chico o mediano que vende en Mercado Libre y arma su próximo pedido a
China. Recibe una lista corta de hipótesis, cada una con su evidencia: quiénes tienen el problema,
qué oferta de 1688 es el mismo producto y qué margen neto deja venderlo en Mercado Libre.

## 2. Por qué ahora

Los compradores votan con las manos cuando escriben una opinión o una pregunta, y con los pies
cuando compran una publicación y dejan pasar otras («+N vendidos», precio, reseñas). La primera
señal dice qué falta; la segunda, si alguien paga por resolverlo. La primera es texto libre
(43.900 textos) y exige inferir qué intentaba hacer cada persona, algo que antes requería
analistas humanos (Timoshenko y Hauser, 2019). Hoy un modelo lo hace por centavos, y otro con visión encuentra en 1688 el mismo producto comparando fotos.

## 3. Método

![Arquitectura: del dato a las hipótesis](docs/arquitectura.svg)

Primero se abren posibilidades y después se intenta matarlas, empezando por los supuestos fatales
más baratos. **Divergente:** el modelo anota qué quiere, qué le duele y qué ganaría cada persona,
citando el texto (el código rechaza citas falsas); las personas se agrupan por su problema, no por
lo que compraron; cada grupo recibe su lienzo de propuesta de valor (Osterwalder et al., 2014) y
de 3 a 6 productos sustitutos. Un ejemplo de dev, 73 personas de 18 búsquedas:

![Lienzo de propuesta de valor del grupo S019](docs/lienzo_ejemplo.svg)

**Convergente:**

| # | Pregunta | Descarta si |
|---|---|---|
| 1 | ¿Se puede traer? | Está prohibido |
| 2 | ¿Se paga por resolver el problema? | Los líderes del grupo vendieron menos de 3.000 |
| 3 | ¿Hay lugar para competir? | HHI > 2.500 o líder típico con 500 reseñas o más |
| 4 | ¿Está en 1688? | Ninguna oferta hallada por imagen es el mismo producto |
| 5 | ¿La demanda cubre el pedido mínimo del proveedor? | El mínimo del proveedor supera el lote |
| 6 | ¿Deja margen? | El margen neto, con el costo puesto en Argentina al dólar y yuan del día, queda bajo 5,19 % |

Los umbrales vienen de Jungle Scout (2 y 3), las guías de fusiones del DOJ y la FTC (HHI) y
Damodaran (margen). Quien propone (DeepSeek) no se evalúa a sí mismo: juzga otro proveedor
(Claude), porque un juez LLM favorece lo que generó (Zheng et al., 2023). La salida dice
«Conviene importar N unidades de X a $A puestas en Argentina y venderlo a $B a ‹grupo›…», ordenada
por la ganancia esperada del lote multiplicada por la probabilidad de superar ese margen.

## 4. Hipótesis y evaluación

La comparación busca medir cuánto aporta la ingeniería sobre una base mínima y barata.

![¿El problema justifica ingeniería? Arquitectura del Patrón Workflow y del Patrón One-Shot](docs/variantes.svg)

**Hipótesis** (prerregistrada en `data/evaluacion/test2/`): el Patrón Workflow descubre
más valor por peso invertido que el mismo modelo con el Patrón One-Shot, un único prompt que recibe el objetivo, las
mismas opiniones, preguntas y búsquedas de Mercado Libre (535 mil tokens), el proceso descripto y
el mismo formato de salida. Las ofertas de 1688 y las reseñas de los competidores dependen de qué
producto se proponga, así que no se pueden dar de antemano: el Workflow las consulta para cada
propuesta y el One-Shot las estima. Las 142 búsquedas se partieron por hash en dev y test antes de leerlas; todo se iteró
en dev. En test, el Workflow corrió 4 veces y el One-Shot 11, con semillas derivadas del
prerregistro (`harness/semillas.py`). Las hipótesis de ambos brazos pasan por el mismo embudo.

## 5. Resultados

El valor de cada hipótesis es la ganancia esperada del primer lote multiplicada por la probabilidad
de superar el margen de referencia; se compara contra el costo de descubrirla.

| Test, por corrida | Corridas | Hipótesis (mín.–máx.) | Valor ajustado por riesgo (media) | Costo (media) | Valor por peso (media; mediana) |
|---|---|---|---|---|---|
| **Patrón Workflow** | 4 | 3–9 | $7,2 millones | USD 11,23 | 403; 250 |
| **Patrón One-Shot** | 11 | 0–1 | −$0,2 millones | USD 0,70 | −128; 0 |

El Workflow dejó entre 3 y 9 hipótesis en cada corrida, siempre con valor positivo. El One-Shot
dejó 4 hipótesis en 11 corridas, 3 de ellas con valor esperado negativo, y 7 corridas sin ninguna.
La diferencia de valor por peso es significativa (permutación unilateral, p = 0,0007, el mínimo
posible con 4 contra 11 corridas). Con el One-Shot, el modelo subestimó el costo puesto en 17 de 21
productos, con una mediana de 1,5 veces (`data/evaluacion/test2/costo_estimado.py`); leer personas no mostró mejores candidatos que pedirlos de una vez, así que el valor
está en la parte convergente. Patricio y Darío validaron por separado y a ciegas las 28 hipótesis,
mezcladas: una vale si los dos marcan como el mismo producto lo propuesto, la publicación de Mercado
Libre y las ofertas de 1688. Coincidieron en 25 de 28; quedaron válidas 21 de 24 del Workflow y las
4 del One-Shot. Contando solo las validadas, el Workflow descubre 327 pesos por peso gastado y el
One-Shot −128 (p = 0,0007; `data/evaluacion/test2/medida2.py`).

## 6. Problemas encontrados y cómo los resolvimos

En orden cronológico:

- **5/11.** La API de búsqueda de Mercado Libre respondió 403, desde la nube y desde una conexión
  hogareña. Pasamos a capturar desde un navegador con sesión iniciada.
- **6/11.** El mismo modelo que proponía (DeepSeek) decidía qué publicaciones competían con su
  propia propuesta, y estaba sesgado: un juez independiente acertó 32 de 40 desacuerdos juzgados a
  ciegas, contra 8 del criterio de DeepSeek, y las propuestas que sobrevivían bajaron de 16,7 a 8,7
  por corrida. Desde entonces quien propone nunca juzga.
- **16 al 19/11.** El programa anterior le ganaba a reglas sin LLM pero no al modelo solo. Lo
  reemplazamos por este proceso.
- **2/12.** 1688 solo permite buscar por imagen con una cuenta verificada con un teléfono chino. Lo
  resolvimos con un actor de Apify que busca sin cuenta.
- **2/12.** Ese primer actor devolvía el precio de venta suelta (pedido mínimo 1 en el 87 % de las
  ofertas). Lo cambiamos por otro que trae los escalones de precio por cantidad, que es lo que paga
  un mayorista.
- **2/12.** La búsqueda por imagen devolvía productos parecidos, no iguales: para un destornillador
  de $74.533, la mediana de las ofertas era ¥2 porque traía puntas sueltas. Agregamos un juez con
  visión que decide si cada oferta es el mismo producto y cuál de sus variantes coincide.

## 7. Limitaciones y próximos pasos

El arancel es fijo (20 % o 35 %), no el de cada producto; las medidas las estima el modelo y el tamaño del lote se estima
con ventas acumuladas, sin saber en cuánto tiempo se hicieron. El próximo paso es medir una variante
intermedia entre el Workflow y el One-Shot: un agente ReAct con las mismas tools, el
mismo objetivo, el mismo embudo y la misma entrada y salida. Está escrito (`harness/react.py`) y
tuvo 4 pilotos en dev (`data/serendipia/emprender_escala_dev_react*.json`): de 11 hipótesis, los filtros dejaron 1
(`hipotesis_escala_dev_react_r3.json`), con USD 0,27 a 0,87 por corrida. En 1688
solo puede buscar las búsquedas con foto de los líderes, y en dev no hay ninguna, así que ahí 1688 se verifica después,
como en el Workflow. En test (`data/evaluacion/test3/PRERREGISTRO.md`, 8 corridas) descubrió 8,9 pesos por peso gastado de media (mediana 0): menos que el Workflow (403; p = 0,0022) y sin diferencia con el One-Shot (−128; p = 0,19).

## Datos, costos y antecedentes

Productos ancla: dev 133, test 136 (`data/escala/`), con 43.900 opiniones y preguntas. Búsquedas,
ofertas de 1688 y reseñas en `data/capturas/`, capturadas del 5/11 al 2/12/2026. Son páginas
públicas sin licencia abierta, sin nombres de usuarios; uso académico.

Costo de la primera corrida de test: DeepSeek Flash USD 0,97 (propone; el más barato que cumple el formato), Claude Haiku
USD 0,55 (decide qué publicaciones compiten), Claude Sonnet USD 5,86 (decide con fotos si una oferta
es el mismo producto) y Apify USD 2,78. Un modelo local no se
midió. Cada llamada queda trazada con tokens, dólares y segundos.

Antecedentes en `CONSIGNA.md`. Áreas de profundización: orquestación con validación y reintento, evaluación con
jueces calibrados contra humanos, y herramientas vía HTTP.

## Correrlo

```
make setup && make todo     # pruebas, embudo y tablero, sin red (o docker build y docker run)
```

Los pasos con claves corren en GitHub Actions (workflow `llm`). Después de capturar a mano las búsquedas de Mercado Libre, la tarea `medir` corre seguidos emparejar, proveedores, emparejar y los filtros.

```
harness/            el programa: pasos del Workflow, el agente ReAct, modelos, herramientas y jueces
skills/             los 4 skills del Workflow y los 2 de los jueces
tests/              pruebas (make test)
data/capturas/      datos crudos de Mercado Libre, 1688 y reseñas
data/escala/        productos, opiniones y preguntas, partidos en dev y test
data/serendipia/    salidas de cada corrida: lienzos, productos e hipótesis
data/evaluacion/    prerregistros y evaluaciones; test2/ tiene la comparación final
data/archivo/       pruebas de datos y pilotos de octubre y noviembre
scripts/            tablero; captura/ junta datos en el navegador; figuras/ dibuja los diagramas
demo/  docs/  informe/
BITACORA.md         el desarrollo, día por día
```

## Uso de asistentes de IA

Usamos Claude Opus 5.5, a través de Claude Code, como asistente de código y de redacción. La
dirección y las decisiones de diseño fueron del equipo. Todos los resultados son responsabilidad
del equipo y se verificaron con el código del repositorio.

## Demo

`demo/demo.py` muestra el Patrón Workflow paso a paso sobre un grupo de la partición de test.

    python demo/demo.py                          # reproduce la corrida 1 de test, grupo por grupo (sin claves)
    python demo/demo.py --modo vivo --grupo S046 # corre el Workflow en vivo

El modo en vivo necesita `DEEPSEEK_API_KEY`, `ANTHROPIC_API_KEY` y `APIFY_TOKEN`; Mercado Libre usa las
capturas guardadas. Video: `demo/faltante_demo.mp4`.

