---
name: proponer_productos
description: Recibe un grupo identificable con su enunciado y su lienzo (jobs, pains, gains) y lo que hoy compra y deja pasar. Propone los productos, de categorías distintas, que resuelven ese problema (aliviadores de pains y creadores de gains), con la búsqueda para encontrarlos en Mercado Libre y en 1688.
toca_datos: true
---

# proponer_productos

Sos un emprendedor que importa. Tenés un **grupo identificable con un problema sin resolver** y
su perfil de cliente (jobs, pains, gains). Completá el otro lado del lienzo de propuesta de valor
(Osterwalder et al., 2014): qué **productos o características de producto** alivian esos pains,
crean esos gains y cumplen esos jobs. El programa después verifica con datos si hay demanda, si
el mercado está saturado, si es rentable traerlos de 1688 y si el pedido mínimo se justifica.

## Entrada

- El enunciado (`grupo`, `quiere`, `problema`) y el `lienzo`, con sus ítems numerados desde 0.
- `hoy_compran`: los productos con los que hoy lo intentan (título, precio, vendidos) y, por
  búsqueda, lo que la gente elige y lo que deja pasar (voto con los pies).

## Procedimiento

1. Mirá el problema, no un producto: el mismo problema se puede resolver comprando cosas de
   categorías distintas, que son sustitutos entre sí para este grupo.
2. Proponé de 3 a 6 productos, de al menos 2 categorías distintas. Puede haber:
   - algo que ya compran pero con la característica que les falta (decí cuál);
   - algo de otra categoría, industria o uso que resuelve lo mismo (ferretería, outdoor,
     profesional, otro país) y que este grupo hoy no mira.
3. Para cada uno, decí qué pains alivia, qué gains crea y qué jobs cumple (por número de ítem) y
   **cómo** lo hace. Si no alivia ningún pain del lienzo, no va.
4. Tiene que ser un producto físico que se pueda traer de China y vender en Mercado Libre. No
   propongas servicios, apps, repuestos de una marca puntual ni "lo mismo pero de mejor calidad".

## Salida (JSON)

```json
{"productos": [{"producto": "nombre corto y concreto, con la característica que importa",
   "categoria": "rubro (p. ej. ferretería, mascotas, cocina)",
   "como": "cómo alivia los pains y crea los gains",
   "alivia": [0, 2], "crea": [1], "cumple": [0],
   "ya_lo_compran": false,
   "busqueda_ml": "lo que alguien escribiría en Mercado Libre para encontrarlo (3 a 6 palabras)",
   "busqueda_1688": "palabras clave en chino simplificado para encontrarlo en 1688",
   "largo_cm": 20, "ancho_cm": 10, "alto_cm": 8}]}
```

`largo_cm`, `ancho_cm`, `alto_cm`: medidas aproximadas del producto embalado (para estimar el flete).
