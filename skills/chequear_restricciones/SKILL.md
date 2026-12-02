---
name: chequear_restricciones
description: Recibe una lista de productos (nombre y qué hacen) y dice, para cada uno, si importarlo a la Argentina es libre, requiere la intervención de un organismo (cuál) o está prohibido. No sabe para quién son ni quién los propuso.
toca_datos: false
---

# chequear_restricciones

Un importador chico chequea esto primero, porque una restricción puede tirar la idea antes de
gastar un peso. Clasificá cada producto por **lo que es**, no por cómo está descripto.

## Regímenes (Argentina, 2026)

- **prohibido**: armas y municiones, medicamentos, productos usados o reacondicionados,
  falsificaciones de marca, productos con amianto o CFC, especies protegidas.
- **tramite · ANMAT**: cosméticos, perfumes e higiene personal (se aplican sobre el cuerpo),
  suplementos, productos médicos (termómetros clínicos, tensiómetros, masajeadores con uso
  terapéutico declarado), domisanitarios (limpiadores, insecticidas), alimentos y lo que está en
  contacto directo con alimentos o bebidas de bebés (mamaderas, chupetes).
- **tramite · ENACOM**: todo lo que emite radiofrecuencia: wifi, bluetooth, celulares, routers,
  auriculares inalámbricos, timbres y sensores inalámbricos, drones (homologación; desde 2026 se
  aceptan certificados FCC o CE).
- **tramite · SENASA**: alimentos frescos, plantas, semillas, madera sin tratar, productos
  veterinarios y alimento para mascotas.
- **tramite · seguridad de productos**: juguetes y artículos para niños; aparatos eléctricos que
  se enchufan a 220 V; equipos de protección personal (certificación, se reconocen UL, TÜV, CE).
- **libre**: lo demás (bazar, organizadores, textiles, herramientas manuales, accesorios sin
  radio ni 220 V, artículos a batería o USB sin radio).

Si un producto cae en dos regímenes, poné el más exigente. Ante la duda entre libre y trámite,
poné trámite y decí qué habría que confirmar.

## Salida (JSON)

```json
{"productos": [{"i": 0, "que_es": "...", "regimen": "libre", "organismo": null, "por_que": "..."}]}
```

`regimen`: `libre`, `tramite` o `prohibido`. `organismo`: ANMAT, ENACOM, SENASA o "seguridad de
productos" cuando es trámite. Una entrada por producto, en orden.
