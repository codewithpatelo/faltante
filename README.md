# Faltante: detección automatizada de desfasajes de importación

TP integrador de IA Agéntica, Maestría en Explotación de Datos (UBA), 2026. Grupo 3.

Los compradores escriben cada día en Mercado Libre qué querían lograr y por qué no lo lograron.
Esa señal puede indicar qué conviene importar. Faltante la lee con modelos
de lenguaje, agrupa a las personas por el problema que comparten, propone qué traer de China y
somete cada propuesta a los seis chequeos que haría un importador experimentado, con datos reales de Mercado Libre y
1688. En test, 224 propuestas dejaron 9 hipótesis verificadas, a USD 1,13 cada una; de las 6
recomendaciones del mismo modelo con un único prompt, solo 1 resistió los mismos chequeos.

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
analistas humanos (Timoshenko y Hauser, 2019). Hoy un modelo lo hace por centavos (8.585 personas
por USD 0,97), y otro con visión encuentra en 1688 el mismo producto comparando fotos.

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

**Hipótesis** (prerregistrada en `data/evaluacion/test2/`): el workflow con herramientas deja más
hipótesis válidas que el mismo modelo con un único prompt que recibe el objetivo, los mismos datos
(535 mil tokens), el proceso descripto y el mismo formato de salida, pero sin herramientas.
Las 142 búsquedas se partieron por hash en dev y test antes de leerlas; test corrió una vez. Las
hipótesis de ambos brazos pasan por el mismo embudo y las validan Patricio y Darío a ciegas.

## 5. Resultados

La medida que importa es el tamaño de las oportunidades descubiertas, en pesos y ajustado por
riesgo, contra lo que costó descubrirlas. Para cada hipótesis, el valor es la ganancia esperada
del primer lote multiplicada por la probabilidad de superar el margen de referencia.

| Test | Hipótesis | Valor ajustado por riesgo | Costo de descubrirlas | Valor por peso invertido |
|---|---|---|---|---|
| **Programa** | 9 | $15,7 millones (USD 9.552) | USD 10,16 | 940 |
| **Un solo prompt** | 1 | $0,17 millones (USD 100) | USD 0,59 | 170 |

El programa descubre 95 veces más valor y rinde 5,5 veces más por peso gastado en descubrirlo. El
baseline sin verificación recomendó 6 productos y 5 no resistieron los datos: subestimó el costo
puesto entre 1,5 y 2,3 veces. Leer personas no mostró mejores candidatos que pedirlos de una vez;
el valor está en la parte convergente. Las 9 incluyen sartén de hierro fundido, cargador USB de
auto a rosca y abrigo impermeable para perros grandes; la validación humana está en curso.

## 6. Problemas encontrados y cómo los resolvimos

En orden cronológico:

- **5/11.** La API de búsqueda de Mercado Libre respondió 403, desde la nube y desde una conexión
  hogareña. Pasamos a capturar desde un navegador con sesión iniciada.
- **6/11.** El mismo modelo que proponía (DeepSeek) decidía qué publicaciones competían con su
  propia propuesta, y estaba sesgado: un juez independiente acertó 32 de 40 desacuerdos juzgados a
  ciegas, contra 8 del criterio de DeepSeek, y las propuestas que sobrevivían bajaron de 16,7 a 8,7
  por corrida. Desde entonces quien propone nunca juzga.
- **16 al 19/11.** El programa anterior le ganaba a reglas sin LLM pero no al modelo solo. Lo
  reemplazamos por este proceso; el relato completo está en `BITACORA.md`.
- **2/12.** 1688 solo permite buscar por imagen con una cuenta verificada con un teléfono chino. Lo
  resolvimos con un actor de Apify que busca sin cuenta.
- **2/12.** Ese primer actor devolvía el precio de venta suelta (pedido mínimo 1 en el 87 % de las
  ofertas). Lo cambiamos por otro que trae los escalones de precio por cantidad, que es lo que paga
  un mayorista.
- **2/12.** La búsqueda por imagen devolvía productos parecidos, no iguales: para un destornillador
  de $74.533, la mediana de las ofertas era ¥2 porque traía puntas sueltas. Agregamos un juez con
  visión que decide si cada oferta es el mismo producto y cuál de sus variantes coincide.

## 7. Limitaciones y próximos pasos

Los jueces acuerdan con una persona en 9 de 11 y 10 de 15 casos (la regla tonta: 7 y 9). El
arancel no usa posición arancelaria, las medidas las estima el modelo y el tamaño del lote se estima
con ventas acumuladas, sin saber en cuánto tiempo se hicieron. Hubo una corrida por brazo, y Patricio supo cuál hipótesis era del baseline antes de validar. El próximo paso es probar las primeras
hipótesis en el mercado con una preventa.

## Datos, costos y antecedentes

Productos ancla: dev 133, test 136 (`data/escala/`), con 43.900 opiniones y preguntas. Búsquedas,
ofertas de 1688 y reseñas en `data/capturas/`, capturadas del 5/11 al 2/12/2026. Son páginas
públicas sin licencia abierta, sin nombres de usuarios; uso académico.

Costo en test: DeepSeek Flash USD 0,97 (propone; el más barato que cumple el formato), Claude Haiku
USD 0,55 (decide qué publicaciones compiten), Claude Sonnet USD 5,86 (decide con fotos si una oferta
es el mismo producto) y Apify USD 2,78. Un modelo local no se
midió. Cada llamada queda trazada con tokens, dólares y segundos.

Antecedentes en `CONSIGNA.md`. Áreas de profundización: orquestación con validación y reintento, evaluación con
jueces calibrados contra humanos, y herramientas vía HTTP.

## Correrlo

```
make setup && make todo     # pruebas, embudo y tablero, sin red (o docker build y docker run)
```

Los pasos con claves corren en GitHub Actions (workflow `llm`). `harness/` programa · `skills/`
prompts · `data/` datos y evaluaciones · `BITACORA.md` desarrollo.
