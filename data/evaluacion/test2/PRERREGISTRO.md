# Prerregistro de la corrida de test del proceso emprendedor (escrito el 2/12/2026, antes de correrla)

**Pregunta.** ¿Descomponer el trabajo (leer a cada persona, agrupar, armar el lienzo de propuesta
de valor y proponer productos sobre el lienzo) deja más hipótesis de importación verificadas que
pedirle lo mismo al modelo en un solo prompt?

**Brazos.** Los dos proponen con el mismo modelo (DeepSeek Flash) y leen las mismas voces y el
mismo mercado. Programa: `harness/emprender.py`. Baseline: un solo prompt por producto ancla
(`de_una.md`), que decide solo qué importar aplicando él mismo los criterios. Los productos de los
dos pasan por la misma parte convergente (`harness/converger.py`), con los mismos jueces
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
2. Hipótesis válidas según Patricio, a ciegas y con los dos brazos mezclados: ¿la publicación de
   Mercado Libre y la oferta de 1688 son el mismo producto, y son lo propuesto? En dev, 1 de 3 lo era.
3. Dónde muere cada producto (chequeo y motivo), por brazo.
4. Costo en USD y tiempo.

**Regla.** El programa aporta frente al baseline si deja más hipótesis válidas (medida 2) y su tasa
(medida 1) es mayor. Se informa la prueba exacta de Fisher unilateral con α = 0,05.

**Lo que esta corrida no puede mostrar.** En dev pasaron 3 de 254 productos (1,2 %): con conteos
así la prueba casi no tiene potencia, y una diferencia chica no será significativa. La demanda del
problema suma los líderes de todos los productos del grupo; el baseline propone de a un producto,
así que ese chequeo le es algo más exigente. Los jueces acuerdan con una persona en 9 de 11 y 10 de
15 casos: por eso la medida 2 es humana.
