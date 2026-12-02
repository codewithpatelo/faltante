// Captura la primera página de búsquedas de 1688 (precio, pedido mínimo, vendidos) desde el
// navegador, parado en una página de s.1688.com. Sin cuenta alcanza para buscar por palabra;
// la búsqueda por imagen pide sesión iniciada.
//
// Uso (consola del navegador, o un agente que maneja el navegador):
//   window.__busquedas1688 = [{clave: "手机支架", url: "https://s.1688.com/selloffer/offer_search.htm?keywords=%CA%D6..."}]
//   (la URL lleva las palabras codificadas en GBK: harness/converger.py --urls las arma)
//   pegar este archivo; el avance queda en window.__captura1688 y el resultado en .salida
(async () => {
  const BUSQUEDAS = window.__busquedas1688;
  const espera = (ms) => new Promise((r) => setTimeout(r, ms));
  const numero = (s) => { const m = s.replace(/\./g, "").match(/(\d+)/); return m ? parseInt(m[1], 10) : null; };
  function leer(doc) {
    return [...doc.querySelectorAll('[class*="offerCard"]')].map((x) => {
      const a = x.closest("a") || x.querySelector("a");
      const m = a && a.href.match(/offer\/(\d+)|offerId=(\d+)/);
      const q = (c) => [...x.querySelectorAll(`[class*="${c}"]`)].map((e) => e.textContent.trim());
      const principal = q("priceMain")[0], decimales = q("priceSub")[0] || "";
      const desc = q("descText");
      const minimo = x.textContent.match(/≥\s*(\d+)/);
      const vendidos = desc.find((d) => /art[ií]culos|vendid|件|piezas/i.test(d));
      const img = x.querySelector("img");
      const titulo = q("title")[0] || (img && img.alt) || "";
      return {
        id: m ? m[1] || m[2] : null,
        titulo: titulo.slice(0, 120),
        precio_cny: principal ? parseFloat(principal + decimales) : null,
        pedido_minimo: minimo ? parseInt(minimo[1], 10) : null,
        vendidos: vendidos ? numero(vendidos) * (/万/.test(vendidos) ? 10000 : 1) : null,
        imagen: img ? img.src.split("?")[0] : null,
      };
    }).filter((o) => o.precio_cny);
  }
  async function capturar(url) {
    const f = document.createElement("iframe");
    f.style.cssText = "position:fixed;left:-9999px;width:1300px;height:1000px";
    f.src = url;
    document.body.appendChild(f);
    try {
      for (let i = 0; i < 40; i++) {
        await espera(500);
        let doc = null;
        try { doc = f.contentDocument; } catch (e) { return { ofertas: [], error: "la página no dejó leerse (¿pide sesión?)" }; }
        if (doc && doc.querySelectorAll('[class*="offerCard"]').length) {
          await espera(1200);
          return { ofertas: leer(doc) };
        }
      }
      return { ofertas: [], error: "sin resultados o la página no cargó" };
    } finally { f.remove(); }
  }
  let cambio = null;
  try { cambio = (await (await fetch("https://open.er-api.com/v6/latest/USD")).json()).rates.CNY; } catch (e) {}
  const salida = { fecha: new Date().toISOString().slice(0, 10), cny_por_usd: cambio,
    fuente: "primera página de s.1688.com por palabra clave, navegador (scripts/captura_1688.js); tipo de cambio de open.er-api.com", busquedas: {} };
  window.__captura1688 = { estado: "corriendo", hechas: 0, de: BUSQUEDAS.length, salida };
  for (const b of BUSQUEDAS) {
    salida.busquedas[b.clave] = { fuente: "palabra", ...(await capturar(b.url)) };
    window.__captura1688.hechas++;
    await espera(1500 + Math.random() * 1500);
  }
  window.__captura1688.estado = "listo";
})();
