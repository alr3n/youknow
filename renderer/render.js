// node render.js <job.json>
// job: {timeline, workers, out}            -> full silent video
//      {timeline, stills:[{t,file,opts}]}  -> PNG stills (cover, review sheet)
const fs = require('fs'), path = require('path'), { spawn, execFileSync } = require('child_process');
let pw; try { pw = require('playwright'); } catch { pw = require('playwright-core'); }
const job = JSON.parse(fs.readFileSync(process.argv[2], 'utf8')), tl = job.timeline;

async function page(browser) {
  const p = await browser.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: 1 });
  p.on('pageerror', e => { console.error('PAGE ERROR', e.message); process.exit(1); });
  await p.goto('file://' + path.join(__dirname, 'stage.html'));
  const dir = path.join(__dirname, 'scenes'); // any new file here is picked up
  for (const f of fs.readdirSync(dir).sort()) if (f.endsWith('.js')) await p.addScriptTag({ path: path.join(dir, f) });
  await p.evaluate(t => setTimeline(t), tl);
  await p.evaluate(async () => { await Promise.all([400, 700, 800].map(w => document.fonts.load(`${w} 40px Bri`, 'Aa1')).concat([400, 600].map(w => document.fonts.load(`${w} 30px Atk`, 'Aa1')))); await document.fonts.ready; });
  return p;
}
async function segment(browser, i, a, b, file) {
  const p = await page(browser);
  const ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-c:v', 'mjpeg', '-r', String(tl.fps), '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-pix_fmt', 'yuv420p', '-vf', 'scale=out_color_matrix=bt709:out_range=tv', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-g', String(tl.fps * 2), file], { stdio: ['pipe', 'inherit', 'inherit'] });
  const done = new Promise((ok, no) => ff.on('close', c => c ? no(new Error('ffmpeg ' + c)) : ok()));
  for (let f = a; f < b; f++) {
    await p.evaluate(t => seek(t), f / tl.fps);
    const buf = await p.screenshot({ type: 'jpeg', quality: 95 });
    if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r));
  }
  ff.stdin.end(); await done; await p.close();
}
(async () => {
  const exe = process.env.YK_CHROMIUM, opt = exe ? { executablePath: exe } : {};
  if (job.stills) {
    const b = await pw.chromium.launch(opt), p = await page(b);
    for (const s of job.stills) { await p.evaluate(([t, o]) => seek(t, o), [s.t, s.opts || {}]); await p.screenshot({ path: s.file }); }
    return b.close();
  }
  const n = Math.round(tl.duration * tl.fps), w = job.workers || 4, dir = path.dirname(job.out);
  const segs = [...Array(w).keys()].map(i => ({ i, a: Math.floor(n * i / w), b: Math.floor(n * (i + 1) / w), file: path.join(dir, `seg${i}.mp4`) }));
  await Promise.all(segs.map(async s => { const b = await pw.chromium.launch(opt); await segment(b, s.i, s.a, s.b, s.file); await b.close(); }));
  const list = path.join(dir, 'segs.txt'); fs.writeFileSync(list, segs.map(s => `file '${s.file}'`).join('\n'));
  execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', list, '-c', 'copy', job.out]);
  segs.forEach(s => fs.unlinkSync(s.file)); fs.unlinkSync(list);
})().catch(e => { console.error(e); process.exit(1); });
