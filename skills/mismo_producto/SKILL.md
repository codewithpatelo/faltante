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
  en vez de digital o eléctrico, otro tamaño o capacidad, la pieza suelta cuando Mercado Libre
  vende un kit de piezas distintas (o al revés), sin motor, sin batería, sin el accesorio que hace
  la diferencia.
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

## Cuántas unidades

Un pack de unidades iguales no es otro producto: es el mismo, en otra cantidad. Si Mercado Libre
vende "x 10" o "pack de 3" y la oferta de 1688 vende la unidad (o al revés), el veredicto es
**mismo** y la diferencia se anota: en `unidades_ml`, cuántas unidades iguales trae la publicación
de Mercado Libre (1 si es una sola o un kit de piezas distintas); en `unidades` de cada oferta,
cuántas unidades iguales cubre el precio de la variante elegida (o de la oferta, si no lista
variantes). Si no se puede saber, 1.

## Salida (JSON)

```json
{"producto": "qué es y cuál es su prestación principal, en una línea", "unidades_ml": 1,
 "ofertas": [{"i": 0, "que_es": "qué es la oferta, en pocas palabras", "veredicto": "mismo", "variante": 2, "unidades": 1}]}
```

Una entrada por oferta, en orden. `veredicto`: `mismo`, `variante` u `otro`. `variante`: el número
de la variante de esa oferta que coincide, o null. `unidades_ml` y `unidades`: enteros de 1 en adelante.
