# Cumplimiento de la consigna

Cada requisito de la consigna oficial (TP integrador, IA Agéntica 2026) y dónde se verifica en el
repo.

| Requisito | Dónde se ve | Estado |
|---|---|---|
| **Utilidad real**: usuario identificable | README, "Qué hace y para quién": el importador chico que vende en Mercado Libre | ✅ |
| **IA generativa en el núcleo** | README, "Por qué necesita un modelo de lenguaje": cuatro pasos con LLM y dos jueces; `skills/` | ✅ |
| **Hipótesis medible contra baseline, partición fija** | `data/evaluacion/test2/PRERREGISTRO.md`; README, "¿Sirve?" | ✅ 4 corridas del Patrón Workflow contra 11 del Patrón One-Shot en test: 403 contra −128 pesos de oportunidad ajustada por riesgo por peso gastado, permutación p = 0,0007. Dos jueces humanos validaron 25 de las 28 hipótesis; contando solo esas, 327 contra −128, p = 0,0007 (`medida2.py`) |
| **Datos verificados** | README, "Datos": fuente, volumen, fecha, cómo se eligieron | ✅ |
| **Economía**: costo por tarea, latencia, elección de modelo | README, "Costo, latencia y elección de modelo"; cada salida guarda tokens, USD y segundos | ✅ |
| **Git con trabajo distribuido** | `git log` | ✅ Patricio: sistematizaba las discusiones del equipo en Meet y WhatsApp en pedidos a Claude; Darío: cliente de Claude como juez y planillas; Nilo y Victoria: planillas del programa anterior |
| **Antecedentes** (mercado y literatura) | Abajo; resumen en el README | ✅ |
| **≥ 2 áreas en profundidad** | README, "Áreas trabajadas en profundidad" | ✅ |
| **Repo replicable** con README, Makefile, skills y reglas | `make setup test converger tablero` desde un clon limpio; `skills/`, `AGENTS.md` | ✅ |
| **Relato del desarrollo** (bloqueos, qué no funcionó, qué cambió el rumbo) | `BITACORA.md` | ✅ |
| **Presentación** (15 min, 10-11/12) | — | ✅ presentada; Darío presenta el jueves 10/12 |

## Criterios de evaluación de la consigna

| Criterio | Peso | Con qué se responde |
|---|---|---|
| Problema, utilidad e hipótesis | 15 % | README: usuario, tarea, hipótesis prerregistrada |
| Diseño del sistema y uso de LLMs | 25 % | README: proceso, diagrama y áreas; `skills/` (contratos), `harness/modelo.py` (errores y reintento) |
| Evaluación, evidencia y costos | 25 % | Patrón One-Shot medido en test por el mismo embudo; fallas analizadas en "Qué tan confiable es"; costo y latencia por paso |
| Ingeniería y trabajo en equipo | 10 % | `make todo` o Docker desde un clon limpio reproducen cada corrida idéntica; 42 pruebas (`make test`); GitHub Actions corre los pasos con LLM; `git log` |
| Exposición y defensa | 25 % | Diapositivas y demo del Patrón Workflow (video en el README); `BITACORA.md` |

Áreas de la lista elegidas: orquestación, evaluación y uso de herramientas (más skills y
observabilidad); detalle en el README.

## Antecedentes

**Mercado.** Las herramientas para vendedores miden *cuánto* se vende y *cuánta* competencia
hay: Nubimetrics (Mercado Libre) rankea categorías por crecimiento y saturación; Jungle Scout,
Helium 10 y el Product Opportunity Explorer de Amazon dan un puntaje de oportunidad con demanda,
competencia y quejas de los listados, y su sugerencia típica es mejorar el producto por su queja. Minea o PiPiADS rastrean productos virales en redes, y los importadores
argentinos completan el circuito a mano: ven el producto, lo buscan en Alibaba o 1688 y cotizan
con un agente (BorderBox, Chilat). Ninguna dice *qué necesidad queda sin atender ni para quién*,
ni intenta refutar la idea antes de recomendarla. Faltante es complementario: parte de la gente,
no del producto, y cada recomendación llega con el dato que no la pudo matar.

**Literatura.** *Necesidades desde reseñas:* Timoshenko y Hauser (2019, *Marketing Science*)
filtran el contenido informativo antes de extraer necesidades; con LLM (2025) igualan a analistas
profesionales (medida: qué proporción de las necesidades de los analistas encuentran). *Ideas
con LLM:* Si, Yang y Hashimoto (2024) encuentran ideas más novedosas que las de expertos, pero el
ranking automático coincide poco con humanos; Terwiesch et al. (2026) miden más intención de
compra en ideas de GPT-4 que en las de personas, pero menos diversidad (1 − similitud coseno
media); Maiden et al. (2025) generan oportunidades más novedosas con reglas de necesidades y
pivotes, juzgadas por otro LLM; Cristofaro et al. (2025) advierten que la IA tiende a lo conocido
al reconocer oportunidades. *Jueces LLM:* Zheng et al. (2023) muestran acuerdo de nivel humano,
con sesgos (posición, autopromoción): hay que calibrarlos contra personas. *Economía:* Kirzner y
Huerta de Soto (el empresario descubre desajustes), preferencia revelada, Bresnahan y Reiss
(1991: con 3 a 5 competidores un mercado ya compite). **Qué aporta Faltante:** separa quien
propone de quien mide, compara contra el Patrón One-Shot con una prueba estadística, y contrasta la necesidad con lo que la gente elige y deja pasar en el mercado real, no con un juez de "novedad".
