# Faltante: detección automatizada de desfasajes de importación

TP integrador de IA Agéntica, Maestría en Explotación de Datos (UBA), 2026. Grupo 3.

Los compradores escriben cada día en Mercado Libre qué querían lograr y por qué no lo lograron.
Esa señal anticipa qué conviene importar, pero nadie la lee a escala. Faltante la lee con modelos
de lenguaje, agrupa a las personas por el problema que comparten, propone qué traer de China y
somete cada propuesta a los seis chequeos de un importador, con datos reales de Mercado Libre y
1688. En test, 224 propuestas dejaron 9 hipótesis verificadas, a USD 1,13 cada una; el mismo
modelo con un único prompt dejó 1 de 6.

## 1. Problema y usuario

La función empresarial descubre desajustes entre lo que la gente necesita y lo que el mercado
ofrece (Kirzner, 1973). El conocimiento para verlos lo producen los consumidores todo el tiempo,
pero está disperso, sin estructura y cambia cada semana (Hayek, 1945). Cybersyn (Chile,
1971-1973) ya intentó procesar información económica dispersa en tiempo real, con télex y modelos
cibernéticos, para un planificador central. Faltante retoma esa idea para el lado opuesto: un
modelo de lenguaje lee esa información donde está escrita y se la entrega al empresario que
arriesga su capital. Y hoy esa apuesta pesa más: la
importación de bienes de consumo marcó un récord de USD 5.362 millones en el primer semestre de
2026 (CEPA).

Buscamos *desfasajes*: un grupo cuyo problema la oferta local deja sin resolver, resuelve a medias
o resuelve mal, y un producto de origen que lo resuelve con margen. Nubimetrics o Jungle Scout
miden cuánto se vende y cuánta competencia hay, no qué necesidad está mal atendida ni para quién.
El usuario es el importador chico o mediano que vende en Mercado Libre y arma su próximo pedido a
China.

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
| 3 | ¿Hay lugar? | HHI > 2.500 o líder típico con 500 reseñas o más |
| 4 | ¿Está en 1688? | Ninguna oferta hallada por imagen es el mismo producto |
| 5 | ¿Cubre el pedido mínimo? | El mínimo del proveedor supera el lote |
| 6 | ¿Deja plata? | Margen neto, con costo puesto al dólar y yuan del día, bajo 5,19 % |

Los umbrales vienen de Jungle Scout (2 y 3), las guías de fusiones del DOJ y la FTC (HHI) y
Damodaran (margen). Quien propone (DeepSeek) no se evalúa a sí mismo: juzga otro proveedor
(Claude), porque un juez LLM favorece lo que generó (Zheng et al., 2023). La salida dice
«Conviene importar N unidades de X a $A puestas y venderlo a $B a ‹grupo›…», ordenada por
ganancia esperada por probabilidad de superar el margen.

## 4. Hipótesis y evaluación

**Hipótesis** (prerregistrada en `data/evaluacion/test2/`): el workflow con herramientas deja más
hipótesis válidas que el mismo modelo con un único prompt que recibe el objetivo, los mismos datos
(535 mil tokens), el proceso descripto y el mismo formato de salida, pero sin herramientas.
Las 142 búsquedas se partieron por hash en dev y test antes de leerlas; test corrió una vez. Las
hipótesis de ambos brazos pasan por el mismo embudo y las validan Patricio y Darío a ciegas.

## 5. Resultados

| | Proponen | Pasan | Tasa | Costo | Tiempo |
|---|---|---|---|---|---|
| Programa, dev | 254 | 3 | 1,2 % | ≈ USD 20 | 86 min |
| **Programa, test** | 224 | **9** | 4,0 % | USD 10,16 | 13 min |
| **Un solo prompt, test** | 6 | **1** | 16,7 % | USD 0,53 | 2 min |

El programa deja nueve veces más hipótesis verificadas, pero no una tasa mayor (Fisher, p = 0,98):
por la regla prerregistrada, no supera al baseline en precisión. Las tasas no son comparables (224
candidatos sin filtrar contra 6 ya elegidos; 1 de 6 es compatible con tasas de 0,4 % a 64 %). Lo
firme: sin verificación, 5 de 6 recomendaciones del modelo eran falsas (subestimó el costo puesto
entre 1,5 y 2,3 veces), y leer personas no mostró mejores candidatos que pedirlos de una vez. El
valor está en la parte convergente. Las 9 incluyen sartén de hierro fundido, cargador USB de auto
a rosca y abrigo impermeable para perros grandes; la validación humana está en curso.

## 6. Problemas y soluciones

- 1688 exige teléfono chino: se busca por imagen con Apify.
- La búsqueda trae lo parecido: un juez con visión decide si es el mismo producto y qué variante.
- El precio era minorista: se usan los escalones por cantidad de cada oferta.
- La API de Mercado Libre responde 403: se captura desde el navegador con sesión.
- El programa anterior no le ganaba al modelo solo y se reemplazó (relato en `BITACORA.md`).

## 7. Limitaciones

Los jueces acuerdan con una persona en 9 de 11 y 10 de 15 casos (la regla tonta: 7 y 9). El
arancel no usa posición arancelaria, las medidas las estima el modelo y el lote sale de ventas
acumuladas. Hubo una corrida por brazo, y Patricio no validó a ciegas.

## 8. Utilidad

Una mala importación inmoviliza un pedido; una hipótesis de Faltante cuesta USD 1,13 y llega con
la evidencia que no pudo refutarla. El próximo experimento es comercial: preventa de las tres
primeras.

## Datos, costos y antecedentes

Productos ancla: dev 133, test 136 (`data/escala/`), con 43.900 opiniones y preguntas. Búsquedas,
ofertas de 1688 y reseñas en `data/capturas/`, capturadas del 5/11 al 2/12/2026. Son páginas
públicas sin licencia abierta, sin nombres de usuarios; uso académico.

Costo en test: DeepSeek Flash USD 0,97 (propone; el más barato que cumple el formato), Claude Haiku
USD 0,55 (qué compite), Claude Sonnet USD 5,86 (visión) y Apify USD 2,78. Un modelo local no se
midió. Cada llamada queda trazada con tokens, dólares y segundos.

Antecedentes en `CONSIGNA.md`. Áreas: orquestación con validación y reintento, evaluación con
jueces calibrados contra humanos, y herramientas vía HTTP.

## Correrlo

```
make setup && make todo     # pruebas, embudo y tablero, sin red (o docker build y docker run)
```

Los pasos con claves corren en GitHub Actions (workflow `llm`). `harness/` programa · `skills/`
prompts · `data/` datos y evaluaciones · `BITACORA.md` desarrollo.
