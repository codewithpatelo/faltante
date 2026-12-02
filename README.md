# Detección automatizada de desfasajes de importación

**Qué hace.** Automatiza la función empresarial (Kirzner; Huerta de Soto) para un importador
chico: lee lo que la gente dice y hace en Mercado Libre, detecta grupos con un problema sin
resolver, propone qué importar para resolverlo y descarta con datos lo que no cierra. Lo que
sobrevive sale como hipótesis para probar, ordenadas por ganancia esperada y riesgo.

TP de IA Agéntica, Maestría en Explotación de Datos (UBA), 2026. Grupo 3.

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
lo que compran no coincide, trae piezas faltantes o no regula». El lienzo, en el formato de
Strategyzer (mapa de valor a la izquierda, perfil del cliente a la derecha; cada ítem cita a
quienes lo dijeron):

| Mapa de valor (lo propuesto) | Perfil del cliente (lo que dijeron) |
|---|---|
| **Producto.** Carburador universal con chicleres regulables y kit de juntas, orings y guías extra | **Trabajos.** Dejar el auto funcionando con una pieza equivalente a la original · que el motor y el carburador regulen bien |
| **Aliviadores de dolores.** Chicleres regulables: corrige la mezcla sin cambiar de carburador · el kit trae las piezas que suelen faltar | **Dolores.** «El chicler que trae no regula» · al producto le faltan piezas (junta, regulador, guías) · lo que llega no es lo que esperaban |
| **Creadores de ganancias.** Orings y juntas de más · cuerpo que no se traba como el de plástico | **Ganancias.** Que traiga piezas de más, como un oring extra · que funcione y el auto quede como nuevo · que no se trabe |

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

## Resultado en dev (2/12/2026)

9.205 personas, 71 grupos, 49 con lienzo, 254 productos propuestos. El embudo: 149 descartados
por saturación, 20 porque 1688 no tiene el mismo producto, 74 por rentabilidad, 8 sin precio de
referencia porque nadie vende lo propuesto, y **3 hipótesis**. La más limpia: carburador PZ19
para cuatriciclos de 50 a 125 cc.

## Qué tan confiable es

- **Jueces contra una persona** (Patricio, a ciegas, `data/evaluacion/emparejar/`): el de
  competidores acuerda en 9 de 11 (regla tonta: 7); el de fotos, en 10 de 15 (regla tonta: 9) y
  acierta 6 de las 8 que acepta. Sirven, con margen de error declarado; 15 casos no alcanzan
  para afirmar más.
- **Errores vistos en las hipótesis:** no reconoce marcas nacionales; confundió un bebedero con
  un comedero doble.
- **Chequeos que hoy no descartan nada:** la demanda del problema (los 47 grupos medibles superan
  el piso, porque Mercado Libre muestra ventas acumuladas, no mensuales).
- **Supuestos:** arancel del 20 % al 35 % sin posición arancelaria; medidas del producto estimadas
  por el LLM; el lote es lo que vendió el competidor típico, sin saber en cuánto tiempo.
- **Sin medir:** el programa no se corrió sobre la partición de test, ni se comparó contra un
  baseline que proponga productos sin el lienzo.

## Datos

| Qué | Volumen | Dónde |
|---|---|---|
| Productos ancla: los 2 más vendidos de cada búsqueda | dev: 133 de 71 búsquedas; test: 136 de 71, apartados por hash antes de leerlos | `data/escala/` |
| Opiniones y preguntas | 43.900 textos (dev: 21.745 → 9.205 personas) | mismos archivos |
| Búsquedas de los productos propuestos | 254, primera página | `data/capturas/captura_ml_emprender_*` |
| Ofertas de 1688 por imagen | 146 productos, con escalones de precio, variantes y peso | `data/capturas/captura_1688_fotos_*` |
| Reseñas de líderes | 52 publicaciones de los finalistas | `data/capturas/captura_resenas_*` |

Mercado Libre se lee desde un navegador con sesión iniciada (la API devuelve 403); 1688, con un
actor de Apify que no necesita cuenta. Solo datos públicos, sin nombres de usuarios; uso académico.

## Correrlo

```
make test         # 24 pruebas, sin red
make converger    # el embudo sobre lo guardado -> data/serendipia/hipotesis_escala_dev.json
make tablero      # la página con el ranking y los lienzos
```

Los pasos con claves corren en GitHub Actions (workflow `llm`, tareas `emprender`, `emparejar`,
`proveedores`): DeepSeek propone, Claude juzga, Apify busca en 1688. Costo medido en dev: USD 1,14
de DeepSeek y unos USD 14 de Claude; el de Apify (más de los USD 5 gratuitos) no quedó medido.

## Mapa

`harness/` el programa · `skills/` los prompts, uno por paso con LLM · `scripts/` captura y
tablero · `data/` capturas, salidas y evaluaciones · `BITACORA.md` qué se probó y qué se
descartó, incluido el programa anterior (jueces C1 a C6, hasta el commit b11d196).
