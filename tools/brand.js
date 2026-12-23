// node tools/brand.js  -> logo, profile picture and cover photo
const fs = require('fs'), path = require('path'); const { chromium } = require('playwright');
const out = path.join(__dirname, '..', 'brand'), font = fs.readFileSync(path.join(__dirname, '../renderer/fonts/bricolage.woff2')).toString('base64');
const N = '#221A5E', G = '#FFC22E', W = '#fff', L = '#B9A8FF';
const ring = (x, y, r, w, c, gap = 1.15) => { const a0 = -Math.PI / 4 + gap / 2, a1 = a0 + 2 * Math.PI - gap, p = a => `${(x + r * Math.cos(a)).toFixed(2)} ${(y + r * Math.sin(a)).toFixed(2)}`; return `<path d="M${p(a0)}A${r} ${r} 0 1 1 ${p(a1)}" fill="none" stroke="${c}" stroke-width="${w}" stroke-linecap="round"/>`; };
const svg = (w, h, s) => `<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}" viewBox="0 0 ${w} ${h}">${s}</svg>`;
const T = (x, y, s, z, c, a = 'start') => `<text x="${x}" y="${y}" font-family="Bri" font-weight="800" font-size="${z}" letter-spacing="-.03em" fill="${c}" text-anchor="${a}">${s}</text>`;
const files = {
  'profile': [1080, 1080, `<rect width="1080" height="1080" fill="${N}"/>` + ring(540, 540, 270, 104, G)],
  'cover': [1640, 720, `<rect width="1640" height="720" fill="${G}"/><circle cx="1430" cy="360" r="380" fill="${N}"/>` + ring(1400, 360, 150, 58, G) + T(250, 350, 'The fact,', 104, N) + T(250, 456, 'plus the part', 104, N) + T(250, 562, 'they leave out.', 104, N)],
  'logo-on-light': [1000, 260, ring(130, 130, 74, 29, N) + T(250, 176, 'YouKnow', 150, N)],
  'logo-on-dark': [1000, 260, `<rect width="1000" height="260" fill="${N}"/>` + ring(130, 130, 74, 29, G) + T(250, 176, 'YouKnow', 150, W)],
};
(async () => {
  fs.mkdirSync(out, { recursive: true });
  fs.writeFileSync(path.join(out, 'mark.svg'), svg(260, 260, ring(130, 130, 74, 29, N)));
  const b = await chromium.launch();
  for (const [n, [w, h, s]] of Object.entries(files)) {
    const p = await b.newPage({ viewport: { width: w, height: h } });
    await p.setContent(`<style>@font-face{font-family:Bri;src:url(data:font/woff2;base64,${font});font-weight:200 800}body{margin:0}svg{display:block}</style>${svg(w, h, s)}`);
    await p.evaluate(() => document.fonts.load('800 40px Bri').then(() => document.fonts.ready));
    await p.screenshot({ path: path.join(out, n + '.png'), omitBackground: true }); await p.close();
  }
  await b.close();
})();
