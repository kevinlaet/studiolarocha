// Post "Sala disponível para locação" (2160x2700). Uso: node exportar-locacao-sala.cjs
const { chromium } = require('playwright'); const path = require('path'); const fs = require('fs');
(async () => {
  const b = await chromium.launch();
  const page = await b.newPage({ viewport: { width: 1200, height: 1500 }, deviceScaleFactor: 2 });
  const erros = []; page.on('requestfailed', r => erros.push(r.url()));
  await page.goto('file://' + path.join(__dirname, 'locacao-sala.html'));
  await page.evaluate(() => document.fonts.ready);
  await page.waitForFunction(() => [...document.images].every(i => i.complete && i.naturalWidth));
  // nada pode sair da arte nem passar por cima das fotos
  const fora = await page.evaluate(() => { const s = document.getElementById('post').getBoundingClientRect();
    const bad = [...document.querySelectorAll('#post *')].filter(e => { const r = e.getBoundingClientRect(); return r.width && (r.left < s.left + 40 || r.right > s.right - 40 || r.bottom > s.bottom - 40) && !e.classList.contains('canto') && !e.closest('.fotos'); }).map(e => e.className || e.tagName);
    const t = document.querySelector('.txt').getBoundingClientRect(), f = document.querySelector('.fotos').getBoundingClientRect();
    if (t.top < f.bottom + 40) bad.push('texto encosta nas fotos');
    return bad; });
  const d = path.join(__dirname, '..', 'locacao-sala'); fs.mkdirSync(d, { recursive: true });
  await page.locator('#post').screenshot({ path: path.join(d, 'post-sala-para-locacao.png') });
  await b.close(); console.log(erros.length || fora.length ? 'PROBLEMA ' + JSON.stringify({ erros, fora }) : 'ok');
})();
