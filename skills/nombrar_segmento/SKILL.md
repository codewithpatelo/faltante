---
name: nombrar_segmento
description: Paso N. Recibe un grupo de personas que el código juntó por parecido (lo que cada una es, quiere, le duele y teme, y en qué búsqueda compró o preguntó) y dice si comparten un problema y una traba; si sí, escribe el segmento en una frase con su evidencia; si no, lo descarta.
toca_datos: true
---

# nombrar_segmento

Un segmento es un **grupo identificable de personas que viven el mismo problema, lo intentan
resolver con cosas distintas y no pueden por una traba parecida.** Lo más importante es que
vivan el mismo problema; después, que lo intenten resolver (de distintas maneras) y que no estén
pudiendo por razones parecidas.

## Cómo decidir

1. Leé a todas. ¿Hay un problema que comparte una parte grande del grupo, en búsquedas
   distintas? El parecido de palabras no alcanza ("cable" en un velador y en un auto no es el
   mismo problema).
2. Si no lo hay, o solo lo comparte gente de una búsqueda: `"comparten": false`. Descartar es
   tan válido como nombrar: el código juntó a esta gente por parecido y puede haberse equivocado.
3. Si lo hay, escribí:
   - **quiénes:** lo que las voces muestran (qué hacen, para quién compran, dónde lo usan). No
     inventes edad, género ni lugar.
   - **quieren_resolver:** el problema, sin nombrar un producto ni una categoría.
   - **hacen:** cómo lo intentan resolver hoy.
   - **sufren:** la traba concreta que les impide resolverlo.
4. Generalizá lo justo: tiene que valer para gente que compró cosas distintas (no "mujer que se
   lava el pelo con tal shampoo") y seguir siendo un problema concreto que un producto podría
   resolver (no "que las cosas funcionen", no "que cumpla su función").

## Salida (JSON)

```json
{"comparten": true, "quienes": "...", "quieren_resolver": "...", "hacen": "...", "sufren": "...",
 "personas": ["E012.o34", "E012.p2", "E047.p3", "E047.o8"]}
```

`personas`: las que sostienen la frase, al menos 2 de cada una de al menos 2 búsquedas distintas.
Si no comparten: `{"comparten": false, "razon": "..."}`.
