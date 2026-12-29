// Story (2160x3840) e carrossel de 2 telas (2160x2700) "Sala disponível para locação".
// Uso: NODE_PATH=$(npm root -g) node exportar-locacao-sala-story-carrossel.cjs
const { chromium } = require('playwright'); const path = require('path'); const fs = require('fs');
const SAIDA = [['story', 'story-sala-para-locacao.png'], ['c1', 'carrossel-1-sala-para-locacao.png'], ['c2', 'carrossel-2-como-funciona.png']];
(async () => {
  const b = await chromium.launch();
  const page = await b.newPage({ viewport: { width: 1200, height: 4800 }, deviceScaleFactor: 2 });
  const erros = []; page.on('requestfailed', r => erros.push(r.url()));
  await page.goto('file://' + path.join(__dirname, 'locacao-sala-story-carrossel.html'));
  await page.evaluate(() => document.fonts.ready);
  await page.waitForFunction(() => [...document.images].every(i => i.complete && i.naturalWidth));
  // nada de texto fora da margem; no story, nada importante nas faixas que o Instagram cobre (topo 250 e rodapé 220)
  const fora = await page.evaluate(() => {
    const bad = [];
    for (const id of ['story', 'c1', 'c2']) {
      const s = document.getElementById(id).getBoundingClientRect();
      for (const e of document.querySelectorAll('#' + id + ' *')) {
        if (e.closest('.ph') || e.classList.contains('canto') || e.closest('.marca') && id === 'c1') continue;
        const r = e.getBoundingClientRect(); if (!r.width) continue;
        if (r.left < s.left + 40 || r.right > s.right - 40 || r.bottom > s.bottom - 40) bad.push(id + ':' + (e.className || e.tagName));
        if (id === 'story' && (r.top < s.top + 250 || r.bottom > s.bottom - 220)) bad.push(id + ' faixa do Instagram:' + (e.className || e.tagName));
      }
      // texto que quebrou em mais linhas do que devia
      for (const e of document.querySelectorAll('#' + id + ' .it, #' + id + ' .selo, #' + id + ' .cta b, #' + id + ' .arraste')) {
        const lh = parseFloat(getComputedStyle(e).lineHeight) || parseFloat(getComputedStyle(e).fontSize) * 1.3;
        if (e.getBoundingClientRect().height > lh * 1.8 + 30) bad.push(id + ' quebrou:' + e.textContent.trim());
      }
    }
    const t = document.querySelector('#c2 .txt').getBoundingClientRect(), f = document.querySelector('#c2 .fotos').getBoundingClientRect();
    if (t.top < f.bottom + 30) bad.push('c2: texto encosta nas fotos');
    const st = document.querySelector('#story .txt').getBoundingClientRect(), al = document.querySelector('#story .alvo').getBoundingClientRect();
    if (al.top < st.bottom + 24) bad.push('story: figurinha encosta no texto');
    const c = document.querySelector('#c2 .cta').getBoundingClientRect(), s2 = document.getElementById('c2').getBoundingClientRect();
    if (c.bottom > s2.bottom - 90) bad.push('c2: botão perto demais do fim');
    return [...new Set(bad)];
  });
  const d = path.join(__dirname, '..', 'locacao-sala'); fs.mkdirSync(d, { recursive: true });
  for (const [id, nome] of SAIDA) await page.locator('#' + id).screenshot({ path: path.join(d, nome) });
  await b.close(); console.log(erros.length || fora.length ? 'PROBLEMA ' + JSON.stringify({ erros, fora }) : 'ok');
})();
