// Captura de la primera página de búsqueda de Mercado Libre, desde tu propio navegador.
// La usa la parte convergente (harness/converger.py): líderes, "+N vendidos", precio y foto.
//
// Por qué así: la API de búsqueda de Mercado Libre devuelve 403 sin token (probado desde la nube y
// desde una conexión hogareña, 2026-11-05). Desde el navegador con sesión iniciada sí se puede
// pedir el listado. La página trae las publicaciones como datos dentro del HTML y las dibuja
// después: se leen esos datos (2-3 s por búsqueda) en vez de dibujar cada página en un marco
// oculto (10-30 s, y el navegador lo congela si la pestaña no está al frente). Probado el 2/12/2026
// sobre una misma carga: 66 de 68 publicaciones idénticas a lo que se ve en pantalla; las 2 que
// diferían eran un título repetido y la última tarjeta, que ahora se recorta.
//
// Cómo se usa:
//   1. Con tu sesión iniciada, abrí https://listado.mercadolibre.com.ar/termo
//   2. En la consola (F12): window.__capturaBusquedas = ["tabla de picar doble faz", ...];
//   3. Pegá este archivo entero y Enter. Al terminar descarga captura_ml_<fecha>.json.
//   4. Guardala en data/capturas/ (se agrega; no se pisa ninguna anterior).
//
// No lee ni envía cookies, tokens ni datos de tu cuenta: solo los datos del listado.

(async () => {
  const BUSQUEDAS = window.__capturaBusquedas;
  if (!BUSQUEDAS || !BUSQUEDAS.length) {
    console.error("[captura] Definí antes window.__capturaBusquedas = [\"...\"] (ver arriba).");
    return;
  }
  if (location.hostname !== "listado.mercadolibre.com.ar") {
    console.error("[captura] Abrí primero https://listado.mercadolibre.com.ar/termo y pegá el script ahí.");
    return;
  }
  const DESCARGAR = window.__capturaDescargar !== false;
  const PARALELO = window.__capturaParalelo || 3;
  const LARGO_DE_TARJETA = 12000;   // una tarjeta ocupa 3-5 mil caracteres; lo que sigue a la última es otra cosa

  function leer(html) {
    // los datos llegan en trozos .q("...") que la página junta; cada publicación es un "polycard"
    const datos = [...html.matchAll(/\.q\("((?:[^"\\]|\\.)*)"\)/g)]
      .map((m) => { try { return JSON.parse('"' + m[1] + '"'); } catch (e) { return ""; } }).join("");
    return datos.split('"polycard":{').slice(1).map((entera) => {
      const s = entera.slice(0, LARGO_DE_TARJETA);
      const g = (re) => (s.match(re) || [])[1];
      const texto = (x) => { try { return JSON.parse('"' + x + '"'); } catch (e) { return x; } };
      const v = s.match(/\+(\d+)\s*(mil)?\s*vendidos/i);
      const foto = g(/"pictures":\[\{"id":"([^"]+)"/);
      const url = g(/"url":"([^"]+)"/) || "";
      return {
        titulo: texto(g(/"title":\{"text":"((?:[^"\\]|\\.)*)"/) || "").trim(),
        // las publicidades no se guardan como publicación propia: url nula
        url: /"ads_promotions"/.test(s) || !url ? null : "https://" + url.replace(/^https?:\/\//, "").split("#")[0].split("?")[0],
        internacional: /internacional/i.test(s) ? 1 : 0,
        vendidos: v ? parseInt(v[1], 10) * (v[2] ? 1000 : 1) : 0,
        // la miniatura en .jpg: la búsqueda por imagen de 1688 no lee .webp
        imagen: foto ? `https://http2.mlstatic.com/D_NQ_NP_2X_${foto}-F.jpg` : null,
        calificacion: parseFloat(g(/Calificación (\d(?:\.\d)?)/)) || null,
        precio: parseInt(g(/"current_price":\{"value":(\d+)/), 10) || null,
      };
    }).filter((p) => p.titulo);
  }

  async function capturar(busqueda) {
    const slug = busqueda.trim().split(/\s+/).map(encodeURIComponent).join("-");
    for (let intento = 0; intento < 2; intento++) {
      try {
        const r = await fetch(`https://listado.mercadolibre.com.ar/${slug}`, { credentials: "include" });
        const html = await r.text();
        const publicaciones = leer(html);
        if (publicaciones.length) return { publicaciones };
        if (/No hay publicaciones que coincidan/i.test(html)) return { publicaciones: [], sin_resultados: true };
      } catch (e) {}
    }
    return { publicaciones: [], error: "la página no trajo publicaciones en dos intentos" };
  }

  const fecha = new Date().toISOString().slice(0, 10);
  const salida = {
    fecha,
    fuente: "primera página de listado.mercadolibre.com.ar, navegador con sesión iniciada (scripts/captura/captura_ml.js)",
    busquedas: {},
  };
  const pendientes = [...BUSQUEDAS];
  window.__captura = { estado: "corriendo", hechas: 0, de: BUSQUEDAS.length, salida };
  await Promise.all(Array.from({ length: PARALELO }, async () => {
    while (pendientes.length) {
      const b = pendientes.shift();
      salida.busquedas[b] = await capturar(b);
      window.__captura.hechas++;
      console.log(`[captura] ${b}: ${salida.busquedas[b].publicaciones.length} publicaciones`);
    }
  }));
  window.__captura.estado = "listo";

  if (DESCARGAR) {
    const blob = new Blob([JSON.stringify(salida, null, 1)], { type: "application/json" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = `captura_ml_${fecha}.json`;
    a.click();
  }
  console.log("[captura] listo");
})();
