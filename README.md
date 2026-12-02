# Detección automatizada de desfasajes de importación

TP integrador de IA Agéntica, Maestría en Explotación de Datos (UBA), 2026. Grupo 3.

## Qué hace y para quién

**Usuario.** El importador chico que vende en Mercado Libre Argentina y tiene que decidir qué
traer de China en su próximo pedido. Hoy lo resuelve copiando lo que ya se vende.

**Qué hace.** Automatiza la función empresarial (Kirzner; Huerta de Soto): lee lo que la gente
dice y hace en Mercado Libre, detecta grupos con un problema sin resolver, propone qué importar
para resolverlo y descarta con datos lo que no cierra. Lo que sobrevive sale como hipótesis para
probar, en pesos, ordenadas por ganancia esperada y riesgo.

**Por qué necesita un modelo de lenguaje.** La materia prima es texto libre (43.900 opiniones y
preguntas) y lo que se extrae es abierto: qué quiere lograr cada persona y qué se lo impide. Con
reglas no se puede enumerar de antemano. El LLM trabaja en cuatro pasos (leer personas, armar el
lienzo, proponer productos, juzgar restricciones) y dos jueces (qué compite, qué oferta es el
mismo producto); agrupar, contar y calcular costos lo hace el código.

## El proceso

La regla de fondo: **el modelo que propone nunca es el que evalúa.** DeepSeek propone; Claude
juzga qué compite y qué oferta es el mismo producto; las cuentas las hace el código.

```mermaid
flowchart TD
    V["🗣️ Votos con las manos<br/>opiniones y preguntas"] --> A
    P["👣 Votos con los pies<br/>+N vendidos, qué se elige y qué se deja pasar"] --> D
    P --> C2
    subgraph abrir["💡 Divergente: abrir (DeepSeek)"]
        A["1 Personas<br/>cada texto, con cita verificada"] --> G["2 Grupos identificables<br/>(sin LLM: Ward, cruzan búsquedas)"] --> L["3 Lienzo de propuesta de valor<br/>trabajos, dolores, ganancias"] --> D["4 Productos sustitutos<br/>alivian dolores, crean ganancias"]
    end
    subgraph matar["🔪 Convergente: supuestos fatales, de barato a caro"]
        C1{"1 ¿Se puede traer?<br/>juez de restricciones"} --> C2{"2 ¿Se paga por el problema?<br/>ventas de los líderes"}
        C2 --> C3{"3 ¿Hay lugar?<br/>HHI y reseñas; Claude Haiku dice qué compite"}
        C3 --> C4{"4 ¿Está en 1688?<br/>búsqueda por imagen (Apify);<br/>Claude Sonnet con visión"}
        C4 --> C5{"5 ¿Cubre el pedido mínimo?<br/>escalones del proveedor"}
        C5 --> C6{"6 ¿Deja plata?<br/>costo puesto, dólar y yuan de API"}
    end
    D --> C1
    C6 --> OK["✅ Hipótesis «Conviene importar…» en pesos,<br/>rankeadas por ganancia esperada × probabilidad"]
    C1 & C2 & C3 & C4 & C5 & C6 -.-> X["❌ descartado, con chequeo y motivo"]
```

**Divergente: del dato al conjunto de productos** (`harness/personas.py`, `harness/emprender.py`)

1. **Personas.** Un LLM lee cada opinión y cada pregunta (votos con las manos) y anota quién
   habla: situación, qué quiere lograr, qué le duele, qué gana, qué teme. Cada anotación cita el
   texto; un guardrail rechaza las citas que no están.
2. **Grupos identificables.** Sin LLM: las personas con un dolor o un temor se agrupan por
   significado (modelo de oraciones y Ward) sin mirar qué producto compraron. Solo siguen los
   grupos que juntan gente de búsquedas distintas.
3. **Lienzo de propuesta de valor** (Osterwalder et al., 2014). Para cada grupo, el LLM escribe
   «‹grupo› que quiere ‹hacer› pero ‹problema›» y su perfil: trabajos, dolores y ganancias, cada
   ítem citando a quienes lo dijeron.
4. **Productos.** Sobre el lienzo, el LLM propone de 3 a 6 productos sustitutos de al menos 2
   categorías, y dice qué dolores alivia y qué ganancias crea cada uno. Ve también los votos con
   los pies del grupo: qué se elige y qué se deja pasar en sus búsquedas.

**Ejemplo real (dev, grupo S019, 73 personas de 18 búsquedas).** «Dueños de autos que hacen
ellos mismos el mantenimiento que quieren que la pieza quede bien en su modelo a la primera pero
lo que compran no coincide, trae piezas faltantes o no regula». Su lienzo de propuesta de valor, en el formato de
Strategyzer (`scripts/lienzo_svg.py`; el de cada grupo está en el tablero):

![Lienzo de propuesta de valor del grupo S019, en el formato de Strategyzer](docs/lienzo_ejemplo.svg)

Pasó los seis chequeos y salió como hipótesis: conviene importar 250 unidades.

**Convergente: lo que chequea un importador, de lo más barato a lo más caro**
(`harness/converger.py`, `harness/emparejar.py`, `harness/proveedores.py`)

| # | Pregunta | Con qué dato | Descarta si |
|---|---|---|---|
| 1 | ¿Se puede traer? | Régimen de importación (juez LLM) | Está prohibido; el trámite queda como riesgo |
| 2 | ¿Se paga por resolver el problema? | "+N vendidos" de los líderes de todos los productos del grupo | Suman menos de 3.000 |
| 3 | ¿Hay lugar? | Ventas y reseñas de los líderes que compiten con el producto | Ventas concentradas (HHI > 2.500) o líder típico con 500 reseñas o más |
| 4 | ¿Está en 1688? | Búsqueda por imagen con la foto de los líderes sin marca; un modelo con visión dice qué ofertas son el mismo producto | Ninguna oferta es el mismo producto |
| 5 | ¿La demanda cubre el pedido mínimo? | Primer escalón de cantidad del proveedor contra lo que vendió el competidor típico | El mínimo supera ese lote |
| 6 | ¿Deja plata? | Precio en Mercado Libre contra costo puesto (flete, arancel, tasa, comisión, impuestos, publicidad, devoluciones), con el precio del escalón del lote y el dólar del día | El margen neto base no llega a la referencia del sector (5,19 %) |

**De dónde sale cada umbral** (ninguno es propio). 3.000 ventas entre los 10 líderes y menos de
500 reseñas: checklist de investigación de producto de Jungle Scout; allá las ventas son
mensuales y Mercado Libre muestra el acumulado, así que acá el piso es más laxo. HHI > 2.500:
«mercado altamente concentrado» en las guías de fusiones del DOJ y la FTC (2010). Margen de 5,19 %:
margen neto del comercio minorista en línea según Damodaran. Cada uno está citado junto a su
constante, arriba de `harness/converger.py` y `harness/costo_puesto.py`.

**Salida.** «Conviene importar N unidades de X de 1688 a $A puestas en Argentina y venderlo a $B
en Mercado Libre a ‹grupo› que quiere … pero …», con ganancia esperada del lote (estimación de
tres puntos sobre los escenarios optimista, base y pesimista), probabilidad de superar el margen
de referencia y riesgos anotados. `scripts/tablero.py` arma la página con el ranking y el lienzo
de cada grupo.

## ¿Sirve? Hipótesis y evaluación

**Hipótesis** (prerregistrada antes de correr, `data/evaluacion/test2/PRERREGISTRO.md`):
descomponer el trabajo en pasos con verificación deja más hipótesis de importación válidas que
pedirle lo mismo al modelo en un solo prompt.

**Baseline: un solo prompt** (`data/evaluacion/test2/de_una.md`). El mismo modelo (DeepSeek
Flash), una sola llamada: recibe el objetivo, los mismos datos que lee el programa (las voces de
los 136 productos y lo que se ofrece en sus búsquedas, 535 mil tokens), el proceso del programa
descripto en el prompt y el mismo formato de salida. No tiene herramientas: lo que el programa
busca en 1688 y en las reseñas, lo estima.

**Partición fija.** Las 142 búsquedas se repartieron por hash en dev y test antes de leerlas.
Todo se iteró en dev; test se corre una sola vez. Las hipótesis de los dos brazos pasan por el
mismo embudo, con los mismos datos reales, jueces y umbrales, y Patricio y Darío validan a
ciegas las que quedan, con los dos brazos mezclados.

| | Proponen | Quedan tras el embudo | Tasa | Costo total | Tiempo de proponer |
|---|---|---|---|---|---|
| Programa, dev | 254 productos | 3 | 1,2 % | unos USD 20 | 86 min |
| **Programa, test** | 224 productos | **9** | 4,0 % | USD 10,16 | 13 min (las personas ya estaban leídas) |
| **Baseline de un solo prompt, test** | 6 hipótesis | **1** | 16,7 % | USD 0,53 más Apify | 2 min |

**Resultado en test (2/12/2026, una sola corrida por brazo).** El programa deja más hipótesis que
pasan el embudo (9 contra 1), pero con menor tasa (4,0 % contra 16,7 %; Fisher unilateral a favor
del programa, p = 0,98) y unas 19 veces el costo. La regla prerregistrada pedía más hipótesis
válidas **y** mayor tasa: la segunda condición no se cumple, así que **no queda demostrado que el
programa le gane al modelo con un solo prompt**; lo que aporta es volumen (USD 1,13 por
hipótesis). Falta la medida 2: la validación humana a ciegas de las 10 hipótesis
(`data/evaluacion/test2/validacion.json`).

**Cómo se lee.** Las tasas no miden lo mismo: los 224 del programa son candidatos antes de
filtrar y los 6 del baseline son los que él mismo ya filtró; con 6 casos, además, 1 de 6 es
compatible con cualquier tasa entre 0,4 % y 64 %. Lo que el test sí muestra: (1) sin
verificación, 5 de las 6 hipótesis del modelo eran falsas, y fueron las herramientas del programa
(1688, reseñas, costo puesto) las que lo detectaron; (2) no hay evidencia de que leer personas y
armar el lienzo genere mejores candidatos que pedírselos al modelo de una vez. El valor medido
está en la parte convergente, no en la divergente.

**Dónde murió cada producto.** Programa: 120 por saturación (ventas concentradas o líderes con
500 reseñas o más), 15 porque 1688 no tiene el mismo producto, 77 por rentabilidad, 3 sin nadie
que lo venda. Baseline: 3 por rentabilidad (el costo puesto real fue de 1,5 a 2,3 veces el que
estimó), 1 por ventas concentradas y 1 por el piso de demanda; sin ese piso cae igual, por
rentabilidad (margen −52 %). El piso no descartó ningún grupo del programa: el resultado no
depende de él.

**Las 9 del programa:** sartén de hierro fundido, cargador USB de auto a rosca, abrigo
impermeable para perros grandes, cortador de papas, top deportivo, power bank de 20.000 mAh,
barra de cortina sin taladrar, palancas de desmontaje de tapizado y fuente bebedero (esta última
con ganancia esperada negativa: pasa el margen base pero no el escenario pesimista). **La del
baseline:** collar de gato para AirTag.

## Qué tan confiable es

- **Jueces contra una persona** (Patricio, a ciegas, `data/evaluacion/emparejar/`): el de
  competidores acuerda en 9 de 11 (regla tonta: 7); el de fotos, en 10 de 15 (regla tonta: 9) y
  acierta 6 de las 8 que acepta. Sirven, con margen de error declarado; 15 casos no alcanzan
  para afirmar más.
- **Errores vistos en las hipótesis de dev:** no reconoce marcas nacionales; confundió un
  bebedero con un comedero doble. De las 3, solo el carburador es limpia.
- **Chequeos que casi no descartan:** la demanda del problema (0 de 47 grupos en dev) y el
  pedido mínimo.
- **Supuestos:** arancel del 20 % al 35 % sin posición arancelaria; medidas del producto estimadas
  por el LLM; el lote es lo que vendió el competidor típico, sin saber en cuánto tiempo.
- **Potencia y ciego.** El baseline entregó 6 hipótesis: con tan pocas, la comparación de tasas
  tiene poca potencia. Patricio vio cuál es la hipótesis del baseline al revisar resultados: el
  ciego vale solo para Darío.

## Datos

| Qué | Volumen | Dónde |
|---|---|---|
| Productos ancla: los 2 más vendidos de cada búsqueda | dev: 133 de 71 búsquedas; test: 136 de 71 | `data/escala/` |
| Opiniones y preguntas | 43.900 textos (dev: 21.745 → 9.205 personas) | mismos archivos |
| Búsquedas de los productos propuestos | dev: 254; test: 224 del programa y 6 del baseline; primera página | `data/capturas/captura_ml_*` |
| Ofertas de 1688 por imagen | dev: 146 productos; test: 110 y 5; con escalones de precio, variantes y peso | `data/capturas/captura_1688_fotos_*` |
| Reseñas de líderes | dev: 52 publicaciones de los finalistas; test: 63 y 4 | `data/capturas/captura_resenas_*` |
| Tipo de cambio | yuan y dólar oficial del día de la captura, de API | dentro de cada captura de 1688 |

**Actualización.** Capturados entre el 5/11 y el 2/12/2026; cada archivo lleva su fecha y se
vuelve a capturar con `scripts/`. **Licencia.** No tienen licencia abierta: son páginas públicas
de Mercado Libre y 1688, sujetas a sus términos de uso; el repo guarda solo lo necesario para
replicar. Mercado Libre se lee desde un navegador con sesión
iniciada (la API devuelve 403); 1688, con un actor de Apify que no necesita cuenta. Solo datos
públicos, sin nombres de usuarios; uso académico. Los datos crudos se agregan, nunca se editan.

## Costo, latencia y elección de modelo

| Paso | Modelo | Por qué | Costo en dev | Tiempo |
|---|---|---|---|---|
| Personas, lienzo, productos, restricciones | DeepSeek Flash | 1,5 millones de tokens: el más barato que sigue el formato | USD 1,14 | 86 min |
| Qué publicaciones compiten | Claude Haiku 5.5 | otro proveedor que quien propone; tarea de texto simple | unos USD 14 entre los dos jueces | minutos |
| ¿Es el mismo producto? | Claude Sonnet 5.5 | necesita visión para comparar fotos | | |
| Búsqueda por imagen en 1688 | Apify (`laptime/1688-scraper`) | no exige cuenta china | USD 9,67 en todo el proyecto (50 corridas, medido en la API de Apify); el test del programa, USD 2,78 | sin medir |

**Alternativas descartadas.** Un solo modelo para todo: quien propone se evaluaría a sí mismo.
Claude también para proponer: más caro por token justo en el paso de mayor volumen. Modelo local:
no medido; el paso de fotos exige visión. Cuenta propia en 1688 en vez de Apify: pide un
teléfono chino verificado.

Por hipótesis final: unos USD 7 en dev y USD 1,13 en test. Cada llamada queda en la traza de su salida con tokens,
dólares y segundos.

## Antecedentes

**Mercado.** Nubimetrics, Jungle Scout y Helium 10 miden cuánto se vende y cuánta competencia hay;
los importadores completan el circuito a mano (ven el producto, lo buscan en 1688, cotizan con un
agente). Ninguna dice qué necesidad queda sin atender ni para quién, ni intenta refutar la idea
antes de recomendarla. **Diferenciación:** parte de la gente
y su problema, no del producto, y cada recomendación llega con el dato que no la pudo matar. De
Jungle Scout tomamos su checklist como chequeos 2 y 3.
**Literatura.** Timoshenko y Hauser (2019) extraen necesidades de reseñas; Terwiesch et al. (2026)
y Si et al. (2024) miden ideas de LLM contra personas; Zheng et al. (2023) muestran que un juez
LLM hay que calibrarlo contra humanos; Osterwalder et al. (2014) dan el lienzo. Métodos, métricas
y resultados de referencia de cada trabajo: `CONSIGNA.md`.

## Áreas trabajadas en profundidad

De la lista de la consigna:

1. **Orquestación.** Un workflow, no un agente: encadenamiento de pasos con validación en cada
   uno y un loop de verificación y reintento contra un criterio automático (las citas existen en
   el texto, el JSON cumple el contrato; si falla, el error vuelve al modelo). `harness/modelo.py`,
   `harness/emprender.py`.
2. **Evaluación.** Benchmark propio con partición fija, prerregistro, baseline de un solo prompt
   por el mismo embudo, y jueces LLM calibrados contra evaluación humana a ciegas y contra la
   regla tonta. `data/evaluacion/`.
3. **Uso de herramientas e integración vía HTTP.** Búsqueda por imagen en 1688 (Apify), tipo de
   cambio (dos API) y visión, con contrato de salida y manejo de errores: un lote caído se anota
   y se reintenta. `harness/proveedores.py`.

También: **skills** (`skills/`, uno por paso con LLM) y **observabilidad y guardrails** (traza de
cada llamada con tokens, dólares, segundos e intentos).

## Limitaciones y próximos pasos

Pocas hipótesis por corrida (3 de 254 en dev, 9 de 224 en test) y una sola corrida por brazo.
El lote sale de ventas acumuladas, sin saber en cuánto tiempo. Faltan la posición arancelaria y las medidas reales de cada producto, el
reconocimiento de marcas nacionales y mostrarle el resultado a importadores reales.

## Correrlo

```
make setup        # dependencias
make test         # 24 pruebas, sin red
make converger    # el embudo sobre lo guardado -> data/serendipia/hipotesis_escala_dev.json
make tablero      # la página con el ranking y los lienzos
make todo         # test, converger y tablero
```

Con Docker: `docker build -t faltante . && docker run faltante` corre `make todo`.

Los pasos con claves corren en GitHub Actions (workflow `llm`; tareas `emprender`, `emparejar`,
`proveedores`, `de_una`), con las claves como secretos del repo.

## Mapa y relato del desarrollo

`harness/` el programa · `skills/` los prompts, uno por paso con LLM · `scripts/` captura y
tablero · `data/` capturas, salidas y evaluaciones · `AGENTS.md` reglas para agentes de código ·
`BITACORA.md` qué se probó, qué no funcionó y qué cambió el rumbo (incluido el programa anterior,
hasta el commit b11d196) · `CONSIGNA.md` cada requisito de la consigna y dónde se cumple.
