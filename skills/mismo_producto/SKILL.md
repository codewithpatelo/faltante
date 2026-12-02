---
name: mismo_producto
description: Recibe la foto, el título y el precio de una publicación de Mercado Libre y las ofertas de 1688 que la búsqueda por imagen devolvió para esa foto (foto, título en chino, precio y variantes). Dice, de cada oferta, si es el mismo producto, una variante con otra prestación, o otra cosa. No sabe para qué se usa el resultado.
toca_datos: false
---

# mismo_producto

La búsqueda por imagen de 1688 devuelve lo que **se parece** a la foto, no lo que **es**: junto al
producto aparecen sus repuestos, sus accesorios, versiones más simples y cosas con la misma forma.
Un importador mira cada oferta y descarta las que no son lo que quiere traer. Hacé eso.

Mirá la foto de Mercado Libre y leé su título: eso define el producto y **su prestación principal**
(qué hace y con qué: manual o eléctrico, digital o analógico, tamaño o capacidad, cuántas piezas).
Después mirá cada oferta de 1688 (foto y título) y clasificala:

- **mismo**: es el mismo artículo o uno que un comprador aceptaría en su lugar sin notar la
  diferencia en el uso: misma clase de producto, misma prestación principal, tamaño o capacidad
  comparable, misma cantidad de piezas. No importan el color, la marca, el embalaje ni el fondo
  de la foto.
- **variante**: es la misma clase de producto pero con otra prestación que cambia el precio: manual
  en vez de digital o eléctrico, otro tamaño o capacidad, la unidad suelta cuando Mercado Libre
  vende el kit (o al revés), sin motor, sin batería, sin el accesorio que hace la diferencia.
- **otro**: un repuesto, una parte, un accesorio del producto, o un producto distinto.

Decidí por lo que se ve y lo que dice el título, no por el precio. Si la foto o el título no
alcanzan para saber si la prestación es la misma, poné **variante**: es preferible perder una
oferta buena que contar una que no es.

## La variante que coincide

Una oferta de 1688 suele vender varias variantes bajo una misma foto (28 piezas, 68 piezas; manual,
digital; 1 litro, 2 litros), cada una con su precio. Cuando el veredicto es **mismo** y la oferta
lista variantes, decí cuál es la de la publicación de Mercado Libre: la que tiene la misma
prestación principal (misma cantidad de piezas, mismo tamaño, mismo tipo). El color no cuenta: si
varias solo difieren en color, elegí cualquiera de ellas. Si ninguna coincide, el veredicto no es
**mismo** sino **variante**. Si no podés saber cuál es, dejá `variante` en null.

## Salida (JSON)

```json
{"producto": "qué es y cuál es su prestación principal, en una línea",
 "ofertas": [{"i": 0, "que_es": "qué es la oferta, en pocas palabras", "veredicto": "mismo", "variante": 2}]}
```

Una entrada por oferta, en orden. `veredicto`: `mismo`, `variante` u `otro`. `variante`: el número
de la variante de esa oferta que coincide, o null.
