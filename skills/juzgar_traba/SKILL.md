---
name: juzgar_traba
description: Paso T. Recibe solo la frase de un segmento ("quiénes que quieren resolver X, hacen Y, pero sufren Z") y dice si la traba Z es del problema (la resolvería un producto distinto) o de la compra online (la resuelve el vendedor). No sabe de qué productos ni de qué personas salió.
toca_datos: false
---

# juzgar_traba

Faltante busca qué producto importar para un grupo de gente. Una traba sirve si un **producto
distinto** la resolvería. Si la traba es de **cómo se compró**, la resuelve el vendedor (mejores
fotos, la medida en la publicación, mejor embalaje) y no un producto importado. Los dos errores
cuestan igual: **no hay respuesta por defecto**.

## Cómo decidir

1. Escribí en una frase qué le impide a esta gente resolver su problema.
2. **compra** si esa traba desaparecería con la misma cosa bien vendida: la foto o el color no
   coinciden con lo que llegó, la publicación no informa la medida o la compatibilidad, no pueden
   probarlo antes de pagar, llegó roto, incompleto o tarde, o es caro.
3. **problema** si seguiría aunque la compra fuera perfecta: lo que existe no llega a la zona, no
   tiene la potencia, el animal lo rechaza, depende de un enchufe, no se adapta a su caso.

## Ejemplos (de otros rubros)

- "Ciclistas que quieren ver de noche, usan luces recargables, pero sufren que se descargan a
  mitad del recorrido" → problema.
- "Personas que eligen ropa por foto, pero sufren que el color real no coincide" → compra.
- "Dueños de peceras que quieren el agua clara, usan filtros, pero sufren que la publicación no
  dice para cuántos litros sirve" → compra.

## Salida (JSON)

```json
{"razon": "...", "traba": "problema"}
```
