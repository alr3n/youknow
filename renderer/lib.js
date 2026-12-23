// YouKnow stage. Everything drawn is a pure function of time, so any frame can
// be rendered on its own and the same episode file always gives the same video.
const C = { gold:'#FFC22E', night:'#221A5E', white:'#FFFFFF', coral:'#FF5A4F', lilac:'#B9A8FF', sky:'#6FC3FF', deep:'#170F47' };
const GROUND = {
  night: { bg:C.night, fg:C.white, soft:'#3A2F86', hi:C.gold, lo:C.lilac },
  day:   { bg:C.gold,  fg:C.night, soft:'#F0AC0C', hi:C.coral, lo:C.white },
  lilac: { bg:C.lilac, fg:C.night, soft:'#9F8BF5', hi:C.night, lo:C.white },
};
const clamp = (x,a=0,b=1)=>Math.max(a,Math.min(b,x)), lerp=(a,b,u)=>a+(b-a)*u, TAU=Math.PI*2;
const io = u=>u<.5?4*u*u*u:1-Math.pow(-2*u+2,3)/2, out=u=>1-Math.pow(1-u,3), lin=u=>u;
const k = (t,t0,dur,e=io)=>e(clamp((t-t0)/dur));
const pop = (t,t0)=>{const u=clamp((t-t0)/.45);return u<=0?0:u>=1?1:1+2.2*Math.pow(u-1,3)+1.2*Math.pow(u-1,2)};
const rnd = i=>{const x=Math.sin(i*127.1+311.7)*43758.5453;return x-Math.floor(x)};
const fmt = n=>Math.round(n).toLocaleString('en-US');
const esc = s=>String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;');
const txt = (x,y,s,o={})=>`<text x="${x}" y="${y}" font-size="${o.size||44}" fill="${o.fill||'#fff'}" text-anchor="${o.a||'middle'}" opacity="${o.o??1}" style="font-weight:${o.w||700};letter-spacing:${o.ls||'-.01em'};font-variant-numeric:tabular-nums" class="${o.c||''}" ${o.tf?`transform="${o.tf}"`:''}>${esc(s)}</text>`;
const circ = (x,y,r,f,o='')=>`<circle cx="${x}" cy="${y}" r="${Math.max(0,r)}" fill="${f}" ${o}/>`;
const line = (x1,y1,x2,y2,s,w=6,o='')=>`<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="${s}" stroke-width="${w}" stroke-linecap="round" ${o}/>`;
const path = (d,s,w=6,f='none',o='')=>`<path d="${d}" stroke="${s}" stroke-width="${w}" fill="${f}" stroke-linecap="round" stroke-linejoin="round" ${o}/>`;
const rect = (x,y,w,h,f,r=0,o='')=>`<rect x="${x}" y="${y}" width="${Math.max(0,w)}" height="${Math.max(0,h)}" rx="${r}" fill="${f}" ${o}/>`;
const g = (tf,s,o=1)=>`<g transform="${tf}" opacity="${o}">${s}</g>`;
const arc = (x,y,r,a0,a1)=>{const p=a=>[x+r*Math.cos(a),y+r*Math.sin(a)],[ax,ay]=p(a0),[bx,by]=p(a1);return `M${ax} ${ay}A${r} ${r} 0 ${Math.abs(a1-a0)>Math.PI?1:0} ${a1>a0?1:0} ${bx} ${by}`};
const SCENES = {}; const scene=(n,f)=>{SCENES[n]=f};

// The mark: a ring with a gap. The gap is what you don't know yet.
function ring(x,y,r,u,col,w){
  const gap=1.15*(1-u), a0=-Math.PI/4+gap/2, a1=-Math.PI/4+TAU-gap/2;
  return u>=.999?circ(x,y,r,'none',`stroke="${col}" stroke-width="${w}"`):path(arc(x,y,r,a0,a1),col,w);
}
let TL=null;
window.setTimeline=tl=>{TL=tl};
function paint(b,t,T,opts={}){
  const G=GROUND[b.ground||'night'], d=b.end-b.start;
  const at=(n,def)=>b.cues&&n in b.cues?b.cues[n]:(def===undefined?1e9:def);
  if(!SCENES[b.scene.type]) throw new Error('No scene called '+b.scene.type);
  const art=SCENES[b.scene.type](t,d,b.scene,at,G);
  let h=`<div class="layer" style="background:${G.bg}"></div><svg width="1080" height="1920" viewBox="0 0 1080 1920">${art}</svg>`;
  const head=opts.title||b.text;
  if(head){const t0=opts.title?-1:at('text',0);const u=b.first&&!('text' in (b.cues||{}))?1:k(t,t0,.3,out);
    h+=`<div class="head" style="color:${G.fg};opacity:${u};transform:translateY(${(1-u)*22}px)${opts.title?';font-size:124px;top:300px':''}">${esc(head)}</div>`}
  if(b.cite&&!opts.title)h+=`<div class="cite" style="color:${G.fg}">Source: ${esc(b.cite)}</div>`;
  if(!opts.title){const grp=b.groups.find((q,i)=>T<(b.groups[i+1]?.s??1e9));
    if(grp)h+=`<div class="cap" style="color:${G.fg}">${grp.words.map(w=>`<span class="${T>=w.s-.04?'on':''}">${esc(w.w)}</span>`).join(' ')}</div>`}
  return h;
}
window.seek=(T,opts={})=>{
  const i=Math.max(0,TL.beats.findLastIndex(b=>T>=b.start)), b=TL.beats[i], p=TL.beats[i-1];
  const cur=document.getElementById('cur'), prev=document.getElementById('prev'), mark=document.getElementById('mark');
  const t=T-b.start, G=GROUND[b.ground||'night'], iris=.38;
  cur.innerHTML=paint(b,t,T,opts);
  if(p&&(p.ground||'night')!==(b.ground||'night')&&t<iris&&!opts.title){
    prev.innerHTML=paint(p,p.end-p.start,p.end);
    cur.style.clipPath=`circle(${io(t/iris)*2100}px at 116px 236px)`;
  }else{prev.innerHTML='';cur.style.clipPath='none'}
  if(b.scene.type==='endcard'){mark.innerHTML='';return}
  const u=opts.title?0:clamp(T/TL.closeAt)*.86;
  mark.innerHTML=ring(116,236,27,u,G.fg,11)+txt(162,250,'YouKnow',{a:'start',size:40,fill:G.fg,w:800,ls:'-.02em'});
};
scene('endcard',(t,d,p,at,G)=>{
  const u=k(t,.05,.5), s=1+.06*Math.sin(clamp((t-.5)/.3)*Math.PI);
  return g(`translate(540 800) scale(${s})`,ring(0,0,170,u,G.hi,62))
    +txt(540,1180,'Now YouKnow.',{size:120,fill:G.fg,w:800,ls:'-.03em'})
    +txt(540,1262,'Sources are in the caption. AI narration.',{size:36,fill:G.fg,c:'a',o:.75*k(t,.3,.3)});
});
