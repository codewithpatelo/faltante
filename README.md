# Faltante: detección automatizada de desfasajes de importación

TP integrador de IA Agéntica, Maestría en Explotación de Datos (UBA), 2026. Grupo 3.

Miles de compradores escriben cada día en Mercado Libre qué intentaban lograr con un producto y
por qué no lo lograron. Esa señal anticipa qué conviene importar, pero nadie la lee a escala.
Faltante la lee con modelos de lenguaje, agrupa a las personas por el problema que comparten,
propone qué traer de China para resolverlo y somete cada propuesta a los seis chequeos que haría
un importador, con datos reales de Mercado Libre y de 1688. Sobre una partición de test
prerregistrada, 224 propuestas se redujeron a 9 hipótesis de importación verificadas, a USD 1,13
cada una. El mismo modelo con un único prompt dejó 1 de 6: cinco de sus recomendaciones no
resistían los datos.

## 1. El problema

La función empresarial consiste en descubrir desajustes entre lo que la gente necesita y lo que
el mercado le ofrece (Kirzner, 1973; Huerta de Soto, 1992). El conocimiento para descubrirlos
existe, pero está disperso (Hayek, 1945): lo producen los consumidores todo el tiempo, en cada
compra, cada queja y cada pregunta, como datos sin estructura, repartidos en miles de
publicaciones y que cambian de una semana a otra. Nadie lo ve entero.

Si ese conocimiento se puede reunir en un solo lugar fue la pregunta del debate del cálculo
económico (Mises, 1920; Hayek, 1945). El proyecto Cybersyn (Chile, 1971-1973, Stafford Beer)
intentó hacerlo para un planificador central: una red de télex reportaba indicadores de
producción de las fábricas a una sala de operaciones, y solo veía lo que cabía en esos
indicadores. Faltante toma el camino inverso. No reemplaza al empresario ni centraliza la
decisión: le amplía la vista. Un modelo de lenguaje lee el conocimiento disperso donde está
escrito, en las palabras de quien lo produjo, y se lo entrega a quien decide y arriesga su
capital.

Argentina importa bienes de consumo como nunca: USD 5.362 millones en el primer semestre de 2026,
20,7 % por encima del récord de 2018 y 15,1 % del total importado, la proporción más alta en 22
años (CEPA). Las compras puerta a puerta ya equivalen a cerca del 40 % de lo que venden los
shoppings en ropa, electrónica, deportes, muebles, decoración y juguetes (Analytica, junio de
2026). En ese mercado entran cada mes importadores nuevos que deciden qué traer con capital
inmovilizado durante meses y sin vuelta atrás.

Lo que esa decisión necesita es un *desfasaje*: un grupo de compradores cuyo problema la oferta
local deja sin resolver, resuelve a medias o resuelve mal, y un producto que existe en origen y lo
resuelve con margen. Las herramientas del vendedor (Nubimetrics, Jungle Scout, Helium 10) miden
cuánto se vende y cuánta competencia hay; ninguna dice qué necesidad está mal atendida ni para
quién. Ese cruce hoy se hace leyendo reseñas a mano, de a un producto por vez.

**Usuario.** El importador chico o mediano que vende en Mercado Libre y arma su próximo pedido a
China. Faltante le entrega una lista corta de hipótesis, cada una con su expediente: quiénes
tienen el problema y con qué palabras lo dicen, qué se vende hoy, qué oferta de 1688 es el mismo
producto, el costo puesto en pesos y lo que podría salir mal.

## 2. Por qué ahora

En Mercado Libre los compradores votan de dos maneras. Votan con las manos cuando escriben una
opinión o una pregunta: ahí cuentan qué querían hacer y qué les falló. Votan con los pies cuando
compran una publicación y dejan pasar otras: eso queda en el «+N vendidos», el precio y las reseñas
de cada una. La primera señal dice qué falta; la segunda, si alguien paga por resolverlo.

La señal con las manos es texto libre: 43.900 opiniones y preguntas en nuestro corpus. Contar
palabras o sentimientos no alcanza; hay que inferir qué intentaba hacer cada persona y qué se lo
impidió, y eso no se enumera de antemano con reglas. Timoshenko y Hauser (2019) necesitaron un
clasificador supervisado y analistas humanos para extraer necesidades de reseñas; un modelo de
lenguaje hace esa lectura por centavos (8.585 personas por USD 0,97). La verificación también era
manual: encontrar en 1688 el mismo producto que se vende en Mercado Libre exige comparar fotos, y
hoy un modelo con visión lo hace a escala.

## 3. Método

![Arquitectura: del dato a las hipótesis](docs/arquitectura.svg)

El proceso sigue la lógica del emprendedor: primero abrir posibilidades, después intentar
matarlas, empezando por los supuestos fatales más baratos de verificar.

**Divergente** (`harness/personas.py`, `harness/emprender.py`). Un modelo lee cada opinión y cada
pregunta y anota qué quiere lograr esa persona, qué le duele y qué ganaría; cada anotación cita el
texto y un control en código rechaza las citas inexistentes. Sin modelo de lenguaje, las personas
se agrupan por el significado de su problema (embeddings y Ward), no por el producto que
compraron, y solo siguen los grupos que cruzan búsquedas distintas. Para cada grupo, el modelo
escribe «‹grupo› que quiere ‹hacer› pero ‹problema›» y su lienzo de propuesta de valor
(Osterwalder et al., 2014), y propone de 3 a 6 productos sustitutos que alivien esos dolores y
creen esas ganancias, mirando qué se compra y qué se deja pasar en sus búsquedas. Un ejemplo de
dev, 73 personas de 18 búsquedas:

![Lienzo de propuesta de valor del grupo S019](docs/lienzo_ejemplo.svg)

**Convergente** (`harness/converger.py`, `harness/emparejar.py`, `harness/proveedores.py`). Seis
chequeos, de lo más barato a lo más caro de verificar:

| # | Pregunta | Dato | Descarta si |
|---|---|---|---|
| 1 | ¿Se puede traer? | Régimen de importación | Está prohibido; un trámite queda como riesgo |
| 2 | ¿Se paga por resolver el problema? | Ventas de los líderes de todos los productos del grupo | Suman menos de 3.000 |
| 3 | ¿Hay lugar? | Ventas y reseñas de los líderes que compiten | HHI > 2.500 o líder típico con 500 reseñas o más |
| 4 | ¿Está en 1688? | Búsqueda por imagen con la foto de los líderes | Ninguna oferta es el mismo producto |
| 5 | ¿La demanda cubre el pedido mínimo? | Escalones de cantidad del proveedor | El mínimo supera el lote |
| 6 | ¿Deja plata? | Costo puesto con flete, arancel, tasas, comisión, impuestos, publicidad y devoluciones, al dólar y yuan del día | Margen neto bajo la referencia del sector (5,19 %) |

Ningún umbral es propio: 3.000 ventas y 500 reseñas vienen del checklist de Jungle Scout, 2.500 de
HHI de las guías de fusiones del DOJ y la FTC, y 5,19 % del margen neto del comercio minorista según
Damodaran. Quien propone (DeepSeek) nunca evalúa su propia propuesta: los jueces son de otro
proveedor (Claude), porque un juez LLM favorece lo que él mismo generó (Zheng et al., 2023).

La salida es una frase verificable: «Conviene importar N unidades de X de 1688 a $A puestas en
Argentina y venderlo a $B en Mercado Libre a ‹grupo› que quiere … pero …». Se ordena por ganancia
esperada del lote, estimada en tres puntos (optimista, base y pesimista), por la probabilidad de
superar el margen de referencia.

## 4. Hipótesis y diseño experimental

**Hipótesis** (prerregistrada, `data/evaluacion/test2/PRERREGISTRO.md`): descomponer el trabajo en
pasos con herramientas y verificación deja más hipótesis de importación válidas que pedirle lo
mismo al modelo en un solo prompt.

**Baseline.** El mismo modelo en una sola llamada recibe el objetivo, los mismos datos que lee el
programa (535 mil tokens), el proceso descripto paso por paso y el mismo formato de salida
(`data/evaluacion/test2/de_una.md`). Es el rival más fuerte sin herramientas: lo que el programa
busca en 1688 y en las reseñas, el baseline lo estima.

**Partición.** Las 142 búsquedas se repartieron por hash en dev y test antes de leerlas. Todo se
iteró en dev; test se corrió una sola vez. Las hipótesis de los dos brazos pasan por el mismo
embudo, con los mismos datos, jueces y umbrales. Medidas: hipótesis que pasan el embudo, validez
según dos personas a ciegas (Patricio y Darío, con los brazos mezclados), dónde muere cada
producto, costo y tiempo.

## 5. Resultados

| | Proponen | Pasan el embudo | Tasa | Costo total | Tiempo de proponer |
|---|---|---|---|---|---|
| Programa, dev | 254 productos | 3 | 1,2 % | unos USD 20 | 86 min |
| **Programa, test** | 224 productos | **9** | 4,0 % | USD 10,16 | 13 min |
| **Baseline, test** | 6 hipótesis | **1** | 16,7 % | USD 0,53 más Apify | 2 min |

El programa deja nueve veces más hipótesis verificadas. La regla prerregistrada exigía además una
tasa mayor y no se cumple (Fisher unilateral, p = 0,98), así que no queda demostrado que el
programa supere al baseline en precisión. Las tasas, con todo, no miden lo mismo: las 224 del
programa son candidatas sin filtrar y las 6 del baseline ya son su selección final; con 6 casos, 1
de 6 es compatible con cualquier tasa entre 0,4 % y 64 %.

Dos resultados son firmes. Sin verificación, cinco de las seis recomendaciones del modelo eran
falsas: subestimó el costo puesto entre 1,5 y 2,3 veces y eligió un mercado concentrado. Y no hay
evidencia de que leer personas y armar el lienzo genere mejores candidatos que pedírselos al modelo
de una vez: el valor medido está en la parte convergente.

En el programa, 120 productos murieron por saturación, 15 porque 1688 no tiene el mismo producto,
77 por rentabilidad y 3 por no tener precio local de referencia. Las nueve hipótesis: sartén de
hierro fundido, cargador USB de auto a rosca, abrigo impermeable para perros grandes, cortador de
papas, top deportivo, power bank de 20.000 mAh, barra de cortina sin taladrar, palancas de
desmontaje de tapizado y fuente bebedero (esta última con ganancia esperada negativa en el
escenario pesimista). La del baseline: collar de gato para AirTag. La validación humana a ciegas
está en curso (`data/evaluacion/test2/validacion.json`).

## 6. Problemas encontrados y cómo se resolvieron

- **1688 exige cuenta con teléfono chino** para buscar por imagen. Se usa un actor de Apify que no
  la necesita.
- **El primer actor devolvía el precio minorista**: pedido mínimo 1 y el precio de la variante más
  barata en el 87 % de las ofertas. El segundo trae escalones por cantidad, variantes y peso.
- **La búsqueda por imagen trae lo parecido, no lo mismo**: para un destornillador de $74.533 la
  mediana daba ¥2 (puntas sueltas). Un juez con visión decide si es el mismo producto y qué variante.
- **Se comparaba contra publicaciones de marca o packs.** El juez de competidores marca las marcas
  reconocidas y las unidades por paquete, y el precio se ajusta.
- **La API de Mercado Libre responde 403.** Se captura desde un navegador con sesión, leyendo los
  datos embebidos en la página (2 a 3 s por búsqueda).
- **Pedir reseñas en tanda dispara el anti-bot.** Se piden de a una, con pausa.
- **El HHI marca saturado con tres vendedores parejos.** Solo se aplica con cuatro o más.
- **El programa anterior** (jueces de dolor y de competencia, hasta el commit b11d196) le ganaba a
  reglas sin LLM pero no al modelo solo, y sus jueces fallaban en los casos límite. Se reemplazó por
  este proceso. El relato completo está en `BITACORA.md`.

## 7. Confiabilidad y limitaciones

Los jueces se midieron contra una persona a ciegas: el de competidores acuerda en 9 de 11 casos (la
regla tonta, 7) y el de fotos en 10 de 15 (la regla tonta, 9), con 6 aciertos en las 8 que acepta.
Sirven con margen de error declarado. Errores vistos: no reconoce marcas nacionales y confundió un
bebedero con un comedero doble. El arancel se toma entre 20 % y 35 % sin posición arancelaria; las
medidas del producto las estima el modelo; el lote sale de ventas acumuladas, sin saber en cuánto
tiempo. Hubo una sola corrida por brazo y Patricio conoció cuál era la hipótesis del baseline antes
de validar: el ciego vale para Darío.

## 8. Utilidad

Para un importador, el costo de una mala decisión es un pedido inmovilizado; el de una hipótesis
de Faltante, USD 1,13 y una revisión de minutos. El programa no reemplaza el criterio del
importador: le entrega candidatos con la evidencia que no los pudo refutar, en el orden en que
conviene cotizarlos. El experimento siguiente es comercial: publicar las tres primeras en
preventa y medir conversión.

## Datos

| Qué | Volumen | Dónde |
|---|---|---|
| Productos ancla (los 2 más vendidos de cada búsqueda) | dev 133, test 136 | `data/escala/` |
| Opiniones y preguntas | 43.900 | mismos archivos |
| Búsquedas de lo propuesto, primera página | dev 254; test 224 y 6 | `data/capturas/captura_ml_*` |
| Ofertas de 1688 por imagen | dev 146 productos; test 110 y 5 | `data/capturas/captura_1688_fotos_*` |
| Reseñas de líderes | dev 52; test 63 y 4 | `data/capturas/captura_resenas_*` |

Capturados entre el 5/11 y el 2/12/2026; cada archivo lleva su fecha y se agrega, nunca se edita.
Son páginas públicas de Mercado Libre y 1688, sin licencia abierta y sujetas a sus términos de uso;
no se guardan nombres de usuarios. Uso académico.

## Costo, latencia y modelos

| Paso | Modelo | Por qué | Costo en test |
|---|---|---|---|
| Personas, lienzo, productos, restricciones | DeepSeek Flash | 1,3 millones de tokens: el más barato que cumple el formato | USD 0,97 |
| Qué compite | Claude Haiku 5.5 | otro proveedor que quien propone | USD 0,55 |
| ¿Es el mismo producto? | Claude Sonnet 5.5 | necesita visión | USD 5,86 |
| Búsqueda por imagen | Apify | no exige cuenta china | USD 2,78 |

Una llamada de Claude para proponer costaría varias veces más por token en el paso de mayor
volumen; un modelo local no se midió. Cada llamada queda en la traza con tokens, dólares y segundos.

## Antecedentes y aporte

Jungle Scout y Nubimetrics miden demanda y competencia; Timoshenko y Hauser (2019) extraen
necesidades de reseñas; Si et al. (2024) y Terwiesch et al. (2026) comparan ideas de LLM con las de
personas; Zheng et al. (2023) calibran jueces LLM contra humanos. Faltante une las dos mitades:
parte de la necesidad de un grupo identificable y la contrasta con el mercado real antes de
recomendarla. Métodos y métricas de cada trabajo, en `CONSIGNA.md`.

## Áreas de profundización

Orquestación (workflow encadenado con validación y reintento contra un criterio automático,
`harness/modelo.py`); evaluación (partición fija, prerregistro, baseline y jueces calibrados contra
humanos, `data/evaluacion/`); herramientas vía HTTP (Apify, visión y tipo de cambio, con contrato y
manejo de errores, `harness/proveedores.py`). Además, un skill por paso con LLM (`skills/`) y
trazas de costo por llamada.

## Correrlo

```
make setup        # dependencias
make test         # 24 pruebas, sin red
make converger    # el embudo sobre los datos guardados
make tablero      # ranking y lienzos en una página
make todo         # todo lo anterior; también con docker build y docker run
```

Los pasos con claves corren en GitHub Actions (workflow `llm`), con las claves como secretos.

`harness/` programa · `skills/` prompts · `scripts/` captura y diagramas · `data/` datos y
evaluaciones · `AGENTS.md` reglas para agentes · `BITACORA.md` desarrollo · `CONSIGNA.md`
requisitos y dónde se cumplen.
