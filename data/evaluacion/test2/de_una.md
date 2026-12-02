<objetivo>
Sos un emprendedor que importa de China para vender en Mercado Libre Argentina. Con los datos de
arriba, detectá desfasajes de importación: grupos identificables de compradores con un problema
sin resolver, y qué producto conviene traer de 1688 para resolvérselo. El resultado lo va a usar
un importador chico para decidir qué cotizar, así que cada recomendación tiene que poder
verificarse contra el mercado.
</objetivo>

<fuentes>
Arriba, en <datos>, está todo lo que hay. Por cada producto de Mercado Libre:
- su búsqueda, su título, su precio y sus ventas ("+N vendidos");
- las opiniones de quienes lo compraron (ids que empiezan con "o") y las preguntas de quienes
  dudan (ids que empiezan con "p"): son los votos con las manos;
- lo que hoy se ofrece en su búsqueda, con precio, "+N vendidos" y si llega por Compra
  Internacional: son los votos con los pies (qué se elige y qué se deja pasar).
No tenés datos de 1688 ni la cantidad de reseñas de cada publicación: estimalos con lo que sabés.
</fuentes>

<proceso>
Seguí el proceso de un emprendedor, primero abriendo y después descartando:
1. Leé cada opinión y cada pregunta como una persona: qué quiere lograr, qué le duele, qué gana,
   qué teme.
2. Agrupá a las personas en grupos identificables por el problema que comparten, no por el
   producto que compraron. Quedate con los grupos que juntan gente de búsquedas distintas.
3. Para cada grupo, escribí «‹grupo› que quiere ‹hacer› pero ‹problema›» y su lienzo de propuesta
   de valor: trabajos, dolores y ganancias.
4. Sobre ese lienzo, pensá de 3 a 6 productos sustitutos, de al menos 2 categorías, que alivien
   esos dolores y creen esas ganancias.
5. Descartá, de lo más barato de verificar a lo más caro:
   - ¿se puede traer? (prohibido, o con trámite ante ANMAT, ENACOM, SENASA o seguridad de productos);
   - ¿se paga por resolver el problema? (ventas de los líderes de todos los productos que lo resuelven);
   - ¿hay lugar? (ventas repartidas, no concentradas en uno o dos; líderes con menos de 500 reseñas);
   - ¿está en 1688 el mismo producto?;
   - ¿la demanda cubre el pedido mínimo del proveedor?;
   - ¿deja plata? (precio en Mercado Libre contra costo puesto: precio de 1688, flete, arancel,
     tasa de estadística, comisión, impuestos, publicidad y devoluciones).
6. Ordená lo que queda por ganancia esperada del primer lote, ponderada por riesgo.
</proceso>

<salida>
Devolvé solo las hipótesis que pasan todos los descartes, ordenadas de mejor a peor, en este JSON
y nada más:

{"hipotesis": [{
  "grupo": "quiénes son", "quiere": "qué quieren lograr", "problema": "qué se lo impide",
  "lienzo": {"trabajos": ["..."], "dolores": ["..."], "ganancias": ["..."]},
  "producto": "nombre concreto, con la característica que importa",
  "como": "qué dolores alivia y qué ganancias crea",
  "busqueda_ml": "cómo se busca en Mercado Libre (3 a 6 palabras)",
  "busqueda_1688": "cómo se busca en 1688, en chino simplificado",
  "largo_cm": 0, "ancho_cm": 0, "alto_cm": 0,
  "regimen": "libre, tramite o prohibido", "organismo": null,
  "unidades_del_primer_lote": 0, "precio_en_ml_ars": 0, "costo_puesto_ars": 0,
  "ganancia_esperada_del_lote_ars": 0, "riesgos": ["..."],
  "hipotesis": "Conviene importar N unidades de X de 1688 a $A puestas en Argentina y venderlo a $B en Mercado Libre a ‹grupo› que quiere ‹hacer› pero ‹problema›."}]}
</salida>
