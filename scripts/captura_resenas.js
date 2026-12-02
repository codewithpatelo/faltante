// Cantidad de reseñas de publicaciones de Mercado Libre, desde tu propio navegador.
// La usa el chequeo de saturación (harness/converger.py): Jungle Scout pide que los líderes tengan
// menos de 500 reseñas, y el listado solo muestra la calificación; la cantidad está en la página
// de cada publicación, que se pide como texto (2 s cada una, sin dibujarla).
//
// Cómo se usa:
//   1. Abrí https://www.mercadolibre.com.ar (tiene que ser www: las publicaciones viven ahí).
//   2. En la consola: window.__resenasDe = ["https://www.mercadolibre.com.ar/.../p/MLA123", ...];
//   3. Pegá este archivo. Al terminar descarga captura_resenas_<fecha>.json; va en data/capturas/.
//
// No lee ni envía cookies, tokens ni datos de tu cuenta.

(async () => {
  const URLS = (window.__resenasDe || []).filter((u) => u.startsWith("https://www.mercadolibre.com.ar/"));
  if (!URLS.length || location.hostname !== "www.mercadolibre.com.ar") {
    console.error("[reseñas] Abrí www.mercadolibre.com.ar y definí window.__resenasDe = [...] con direcciones de publicaciones.");
    return;
  }
  const PARALELO = 3;
  const salida = { fecha: new Date().toISOString().slice(0, 10),
    fuente: "cantidad de reseñas en la página de cada publicación (scripts/captura_resenas.js)", resenas: {}, sin_dato: [] };
  const pendientes = [...URLS];
  window.__resenas = { estado: "corriendo", hechas: 0, de: URLS.length, salida };
  await Promise.all(Array.from({ length: PARALELO }, async () => {
    while (pendientes.length) {
      const u = pendientes.shift();
      try {
        const html = await (await fetch(u, { credentials: "include" })).text();
        const m = html.match(/ui-pdp-review__amount[^>]*>\s*\(([\d.]+)\)/);
        // una publicación sin calificaciones no muestra el contador: son 0 reseñas, no un dato faltante
        if (m) salida.resenas[u] = parseInt(m[1].replace(/\./g, ""), 10);
        else if (/ui-pdp-title/.test(html)) salida.resenas[u] = 0;
        else salida.sin_dato.push(u);
      } catch (e) { salida.sin_dato.push(u); }
      window.__resenas.hechas++;
    }
  }));
  window.__resenas.estado = "listo";
  if (window.__resenasDescargar !== false) {
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([JSON.stringify(salida, null, 1)], { type: "application/json" }));
    a.download = `captura_resenas_${salida.fecha}.json`;
    a.click();
  }
  console.log("[reseñas] listo");
})();
