# Segmentos nombrados en lugar de trabajos (dev, escrito el 1/12 antes de correrlo)

**Qué cambia.** Se saca el paso J (reescribir cada tarjeta como un "trabajo"): la revisión humana
del 19/11 lo encontró redundante con la tarjeta y ruidoso (en 745 de 8.047 personas dedujo un
trabajo sin que la tarjeta dijera qué quería lograr; "le sale mal" copiaba el dolor o convertía un
temor en dolor). En su lugar:

1. **S (código).** Ward sobre las tarjetas de quienes tienen un dolor o un temor, con quién es, qué
   quiere lograr, qué le duele y qué teme, sin el producto ni la ganancia; cortado en grupos de 60
   personas en promedio, lo que leen los pasos N y B de cada grupo.
2. **N (LLM).** Cada grupo que cruza búsquedas se nombra como "[quiénes] que quieren resolver X,
   hacen Y, pero sufren Z", citando 2 personas de cada una de 2 búsquedas, o se descarta.
3. **T (otro llamado).** Solo con la frase, decide si la traba es del problema o de la compra
   online; si es de la compra, se descarta.

Por qué así y no que el LLM arme la lista: en la exploración del 19/11 (rama explorar-segmentos,
`explorar_taxonomia_dev.json`) Patricio juzgó a ciegas 10 segmentos: agrupar por parecido y que
el LLM nombre o descarte, 3 de 4 válidos; el LLM armando la lista (TnT-LLM), 2 de 6, y 0 de 4
entre los que cruzaban muchas búsquedas (`juicio_patricio_segmentos.json`). Con la traba juzgada
por el mismo LLM que nombra se colaron 6 de 23 trabas de compra: por eso T es un llamado aparte.

**Medida.** Oportunidades distintas no descartadas por el embudo en dev, mismo embudo, jueces y
presupuesto del paso B.
**Regla.** Reemplaza a la versión por trabajos si deja más que ella en dev (30 de 231). Se informa
también contra B3 en dev (31 de 230). Además Patricio juzga a ciegas una muestra de frases: las
que T aceptó y las que descartó por compra, mezcladas, con la pregunta "¿es un grupo identificable
que vive el mismo problema con una traba concreta que un producto podría resolver?". Una sola
corrida, por el plazo; se declara. Test no se vuelve a correr.
