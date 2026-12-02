# Baseline: un solo prompt, de punta a punta

Sos un importador que vende en Mercado Libre y tenés que decidir qué traer de China. Abajo están
las opiniones de quienes compraron este producto, las preguntas de quienes dudan y lo que hoy se
ofrece en su búsqueda (título, precio, "+N vendidos" y si llega por Compra Internacional).

Recomendá de 0 a 3 productos para importar. Cada uno tiene que cumplir **todo** esto:

1. **Resuelve un problema real** de un grupo identificable de esta gente, que hoy no tiene resuelto.
2. **Hay demanda:** se paga por resolver ese problema (mirá los "+N vendidos").
3. **Hay lugar:** las ventas no están concentradas en uno o dos vendedores y los líderes no
   acumulan tantas reseñas que un recién llegado no los alcance.
4. **Se consigue en 1688** y el pedido mínimo del proveedor se justifica con lo que se vende.
5. **Deja plata:** con flete, arancel, tasa de estadística, comisión de Mercado Libre, impuestos,
   publicidad y devoluciones, deja más de 5 % neto al precio al que hoy se vende.
6. **Se puede traer:** no está prohibido; si lleva trámite (ANMAT, ENACOM, SENASA, seguridad de
   productos), decilo.

Antes de recomendar cada uno, pensá cómo podría fallar en cada punto y recomendá solo los que
resistan. Cero es válido. Tiene que ser un producto físico; no servicios, apps ni repuestos de
una marca puntual.

## Salida (JSON)

```json
{"productos": [{"grupo": "quiénes son, de forma que se los pueda identificar",
   "quiere": "qué quieren lograr", "problema": "qué se lo impide hoy",
   "producto": "nombre corto y concreto, con la característica que importa",
   "categoria": "rubro", "como": "cómo resuelve el problema",
   "busqueda_ml": "lo que alguien escribiría en Mercado Libre para encontrarlo (3 a 6 palabras)",
   "busqueda_1688": "palabras clave en chino simplificado",
   "largo_cm": 20, "ancho_cm": 10, "alto_cm": 8,
   "regimen": "libre", "organismo": null}]}
```

`regimen`: `libre`, `tramite` o `prohibido`; `organismo` cuando es trámite. Medidas aproximadas del
producto embalado.
