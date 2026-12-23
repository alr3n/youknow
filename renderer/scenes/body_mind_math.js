// Fingers, glow, doorways, QR codes, Benford, and shared evidence scenes
function finger(x,y,s,o){ // o: w wrinkles 0-1, v vessel width, nerve, cut 0-1
  const W=o.w; let e='M-120 420L-120 -40'; // outline ripples as the pulp shrinks
  const N=26;for(let i=0;i<=N;i++){const a=Math.PI+i/N*Math.PI,r=1+.035*W*Math.sin(i*2.6);e+=`L${120*r*Math.cos(a)} ${-40+170*r*Math.sin(a)}`}
  e+='L120 420Z';
  let q=path(e,'#E79A6B',0,'#F4B183');
  if(o.v!=null){const z=o.v;q+=path('M0 420C-10 300 14 210 0 110M0 250C-50 220 -66 170 -62 90M0 210C52 180 66 120 62 50M0 110C-8 40 6 -20 0 -90M0 40C-34 10 -44 -40 -40 -80M0 30C36 0 44 -50 38 -90',C.coral,4+22*z)}
  if(o.nerve){const c=o.cut||0;q+=path('M-86 420C-92 330 -70 300 -84 230',C.night,11)+path('M-84 '+(230-0)+'C-92 160 -70 80 -84 -20',C.night,11,'none',`opacity="${1-.75*c}"`);if(c)q+=rect(-116,214,64,44*c,'#F4B183')+line(-112,214,-56,214+44*c,C.coral,9)+line(-56,214,-112,214+44*c,C.coral,9)}
  [[-130,70],[-88,92],[-44,100],[0,96],[44,88],[92,70]].forEach(([yy,w],i)=>{const l=w*W;q+=path(`M${-l} ${yy}q${l*.5} ${i%2?20:-20} ${l} 0t${l} 0`,'#B9683C',9,'none',`opacity="${W}"`)});
  return g(`translate(${x} ${y}) scale(${s})`,q);
}
const drops=(t,n,x0,x1,h=680)=>{let s='';for(let i=0;i<n;i++){const y=640+((rnd(i)*700+t*70)%h);s+=path(`M${x0+rnd(i+20)*(x1-x0)} ${y}q-26 40 0 50q26 -10 0 -50Z`,'#2F7FE0',10,'#2F7FE0')}return s};
scene('finger',(t,d,p,at,G)=>{
  const u=k(t,at('go',.2),p.dur||1.3), w=lerp(p.w?.[0]??0,p.w?.[1]??1,u), v=p.v?lerp(p.v[0],p.v[1],u):null;
  if(p.two){const c=at('a',.2),u2=k(t,c,1.6);return drops(t,16,60,1020,520)+finger(310,850,1,{w:u2,v:null,nerve:1})+finger(770,850,1,{w:0,v:null,nerve:1,cut:k(t,at('cut',0),.2)})
     +rect(0,1212,1080,80,G.bg)+txt(310,1268,'healthy nerve',{size:42,fill:G.fg})+txt(770,1268,'damaged nerve',{size:42,fill:G.fg})}
  const lab=(n,x,y,s,a)=>txt(x,y,s,{a:'start',size:42,fill:G.fg,o:k(t,at(n),.3)});
  return (p.water===false?'':(p.x?drops(t,14,440,1020,600):drops(t,22,60,1020)))+finger(p.x||540,900,1.3,{w,v,nerve:p.nerve})+(p.x?lab('water',60,700,'Water gets in')+lab('nerve',60,860,'Nerves react')+lab('vessel',60,1020,'Vessels tighten')+lab('fold',60,1180,'Skin folds'):'')
    +rect(0,1290,1080,630,G.bg);
});
scene('marbles',(t,d,p,at,G)=>{ // same 12 marbles; wet lane A really runs 12% faster
  const lane=(y,name,rate,col,t0)=>{let s=txt(84,y-92,name,{a:'start',size:44,fill:G.fg})+rect(84,y-60,300,130,G.soft,65)+rect(696,y-60,300,130,G.soft,65);
    const done=clamp((t-t0)*rate,0,12);for(let i=0;i<12;i++){const u=io(clamp(done-i)),r=Math.floor(i/6),c=i%6;const x=lerp(128+c*42,740+c*42,u),yy=y-15+r*42-Math.sin(u*Math.PI)*90;s+=circ(x,yy,18,col)}return s};
  const wet=at('wet',.4),dry=at('dry'),D=t>=dry, T=D?dry:wet, r=D?3.4:12/Math.max(2,Math.min(dry,d)-wet-.25);
  return lane(790,'Wrinkled fingers',D?r:r*1.12,C.coral,T)+lane(1080,'Smooth fingers',r,C.night,T)
    +txt(996,1230,D?'Dry marbles: no difference':'Wet marbles: 12% faster',{a:'end',size:48,fill:G.fg,w:800,o:D?1:k(t,at('pct'),.25)});
});
scene('versus',(t,d,p,at,G)=>{ // two studies that disagree
  const card=(x,q,c0,rot)=>{const v=pop(t,at(c0,0));return g(`translate(${x} 900) rotate(${rot}) scale(${v})`,rect(-215,-270,430,540,C.white,14)+txt(0,-150,q[0],{size:96,fill:C.night,w:800})+(q[2]==='yes'?path('M-72 0L-20 56L80 -56',C.coral,30):line(-74,-22,74,-22,C.night,26)+line(-74,34,74,34,C.night,26))+txt(0,160,q[1],{size:46,fill:C.night})+(q[3]?txt(0,212,q[3],{size:33,c:'a',fill:C.night}):''))};
  return card(300,p.a,'a',-4)+card(780,p.b,'b',3);
});
// --- Glow
function body(x,y,s,gl){const d='M0 -300C62 -300 92 -250 88 -190C86 -140 60 -104 40 -92L40 -56C120 -36 190 -10 204 80L226 330L-226 330L-204 80C-190 -10 -120 -36 -40 -56L-40 -92C-60 -104 -86 -140 -88 -190C-92 -250 -62 -300 0 -300Z';
  return g(`translate(${x} ${y}) scale(${s})`,`<radialGradient id="gl" gradientUnits="userSpaceOnUse" cx="0" cy="-190" r="430"><stop offset="0" stop-color="#FFF3C4"/><stop offset=".3" stop-color="${C.gold}"/><stop offset="1" stop-color="#6B4FD8"/></radialGradient><filter id="bl" x="-60%" y="-60%" width="220%" height="220%"><feGaussianBlur stdDeviation="38"/></filter>`
   +`<path d="${d}" fill="${C.gold}" filter="url(#bl)" opacity="${gl*.85}"/><path d="${d}" fill="${C.deep}" stroke="#4A3DA0" stroke-width="5"/><path d="${d}" fill="url(#gl)" opacity="${gl}"/>`)}
scene('glow',(t,d,p,at,G)=>{
  const gl=lerp(p.from??0,p.to??1,k(t,at('lit',.2),p.dur||1.4))*(1-.08*Math.sin(t*2.2)); let s=body(540,p.five?870:920,p.five?.88:1,gl);
  if(p.camera)s+=g('translate(150 1130)',rect(-70,-50,140,100,C.white,14)+rect(70,-30,46,60,C.lilac,8)+circ(-28,0,18,C.night))+[0,1,2,3,4,5].map(i=>{const u=((t*.7+i/6)%1);return circ(lerp(430,280,u),lerp(820+i*40,1130,u),8,C.gold,`opacity="${gl*Math.sin(u*Math.PI)}"`)}).join('');
  if(p.five)for(let i=0;i<5;i++)s+=circ(220+i*160,1262,26*pop(t,at('five',.3)+i*.1),C.gold);
  return s;
});
scene('photons',(t,d,p,at,G)=>{
  let s='';for(let i=0;i<16;i++){const x=150+(i%4)*260+(rnd(i)-.5)*90,y=650+Math.floor(i/4)*165+(rnd(i+5)-.5)*60,w=t*1.7+rnd(i)*TAU,dx=16*Math.sin(w),dy=14*Math.cos(w*1.2),ph=(t*.55+rnd(i+33))%1,f=ph<.12?1-ph/.12:0,a=rnd(i+44)*TAU;
    s+=line(x+dx-24,y+dy,x+dx+24,y+dy+10,G.lo,9)+circ(x+dx-26,y+dy,20+14*f,f?C.gold:C.lilac)+circ(x+dx+26,y+dy+10,14,C.coral);
    if(ph>.05){const r=ph*230,q=(1-ph);let pt=`M${x} ${y}`;s+=g(`translate(${x+dx+r*Math.cos(a)} ${y+dy+r*Math.sin(a)}) rotate(${a*57.3})`,path('M-30 0q7 -18 15 0t15 0t15 0',C.gold,7),q)}}
  return s;
});
scene('thousand',(t,d,p,at,G)=>{ // 1,000 dots, one lit
  let s='';const lit=k(t,at('one',d*.4),.4);for(let i=0;i<1000;i++){const x=96+(i%40)*22.8,y=600+Math.floor(i/40)*25.5,on=i===517;s+=circ(x,y,on?lerp(7.5,20,lit):7.5,on?C.gold:'#5A4BC4')}
  return s;
});
scene('day_curve',(t,d,p,at,G)=>{
  const x=h=>110+(h-8)/14*860,f=h=>.18+.82*Math.exp(-Math.pow((h-16)/3.1,2)),y=h=>1150-480*f(h),u=k(t,at('low',.1),at('peak',d*.6)-at('low',.1)+.2,lin),H=lerp(9.5,16,u);
  let q=`M${x(8)} ${y(8)}`;for(let h=8.2;h<=22;h+=.2)q+=`L${x(h)} ${y(h)}`;let q2=`M${x(9.5)} ${y(9.5)}`;for(let h=9.6;h<=H;h+=.1)q2+=`L${x(h)} ${y(h)}`;
  let s=path(q,G.soft,10)+path(q2,C.gold,14)+circ(x(H),y(H),70,C.gold,`opacity="${.3*f(H)}"`)+circ(x(H),y(H),30,C.gold)+line(110,1170,970,1170,G.soft,6);
  [[10,'10 am'],[16,'4 pm'],[21,'9 pm']].forEach(([h,l])=>s+=txt(x(h),1226,l,{size:38,fill:G.fg}));
  return s+txt(970,1272,'Shape simplified from the study',{a:'end',size:28,c:'a',fill:G.fg,o:.75});
});
// --- Doorways
const room=(x,y,w,h,G)=>rect(x,y,w,h,G.lo,10)+rect(x,y,w,h,'none',10,`stroke="${G.fg}" stroke-width="12"`);
const walker=(x,y,has,G,s=1)=>circ(x,y,34*s,G.fg)+(has>0?rect(x+18*s,y-74*s,54*s,54*s,C.coral,10,`opacity="${has}"`):'');
scene('rooms',(t,d,p,at,G)=>{
  const go=at('go',.3),u=k(t,go,at('stop',d-.4)-go,lin),Y1=700,Y2=1010,h=210; let s='';
  if(p.simple){s+=room(84,640,440,560,G)+room(556,640,440,560,G)+rect(510,850,60,150,G.lo);const x=lerp(180,900,io(u));
    return s+walker(x,930,x>540?1-clamp((x-540)/110):1,G,1.3)+(x>700?txt(x,850,'?',{size:130,fill:G.fg,w:800}):'')}
  s+=room(84,Y1,912,h,G)+room(84,Y2,440,h,G)+room(556,Y2,440,h,G)+rect(510,Y2+60,60,90,G.lo);
  const x=lerp(150,900,u);s+=walker(x,Y1+120,1,G)+walker(x,Y2+120,x>540?1-.8*clamp((x-540)/140):1,G);
  return s+txt(84,Y1-22,'Same room',{a:'start',size:42,fill:G.fg})+txt(84,Y2-22,'Through a door',{a:'start',size:42,fill:G.fg});
});
scene('scenes_filed',(t,d,p,at,G)=>{
  const f=k(t,at('door',d*.45),.9),fr=(x,o,has,lab)=>g(`translate(${x} 900)`,rect(-250,-250,500,430,G.lo,18)+rect(-250,-250,500,430,'none',18,`stroke="${G.fg}" stroke-width="12"`)+circ(0,40,60,G.fg)+(has?rect(50,-120,92,92,C.coral,14):'')+txt(0,250,lab,{size:46,fill:G.fg}),o);
  return fr(lerp(540,-20,f),1,1,'scene one')+fr(lerp(1500,620,f),1,0,'scene two');
});
scene('four_tests',(t,d,p,at,G)=>{
  let s='';for(let i=0;i<4;i++){const v=pop(t,at('go',.3)+i*.32),x=300+(i%2)*480,y=760+Math.floor(i/2)*300;
    s+=g(`translate(${x} ${y}) scale(${v})`,rect(-205,-125,410,250,G.soft,16)+rect(-110,-30,80,90,C.lilac)+rect(30,-28,80,88,C.gold)+line(-150,60,150,60,G.fg,6)+txt(0,-70,'Test '+(i+1),{size:42,fill:G.fg}))}
  return s+rect(330,1212,36,36,C.lilac)+txt(380,1243,'no door',{a:'start',size:38,fill:G.fg})+rect(580,1212,36,36,C.gold)+txt(630,1243,'door',{a:'start',size:38,fill:G.fg});
});
scene('busy_mind',(t,d,p,at,G)=>{
  let s=circ(540,900,200,G.fg)+path('M440 1070L440 1200L640 1200L640 1070',G.fg,10,G.fg);const n=p.n||9,fall=at('trip');
  for(let i=0;i<n;i++){const v=pop(t,at('load',.2)+i*.13),a=i/n*TAU+t*.5,drop=i%3===0?k(t,fall+i*.08,.9,u=>u*u):0,x=540+300*Math.cos(a),y=890+250*Math.sin(a)+drop*700;
    if(v)s+=g(`translate(${x} ${y}) rotate(${drop*120}) scale(${v})`,rect(-38,-38,76,76,[C.coral,C.white,C.night][i%3],[14,38,8][i%3],`stroke="${G.fg}" stroke-width="5"`),1-drop)}
  return s+rect(0,1290,1080,630,G.bg)+rect(498,858,84,84,C.coral,14);
});
// --- QR: `m` is a real, scannable matrix added by the pipeline
function qr(m,S,x,y,hide){const c=S/(m.length+8);let s=rect(x,y,S,S,C.white,10);m.forEach((r,j)=>r.forEach((b,i)=>{if(b)s+=rect(x+(i+4)*c-.3,y+(j+4)*c-.3,c+.6,c+.6,C.night)}));return s}
scene('qr',(t,d,p,at,G)=>{
  const S=640,x=220,y=590; let s=qr(p.m,S,x,y);
  const h=(cx,cy,r,q)=>circ(x+cx*S,y+cy*S,r*S*pop(t,q),C.coral);
  if(p.damage)s+=h(.55,.52,.105,p.held?-1:at('a',.5))+h(.40,.70,.07,p.held?-1:at('a',.5)+.35)+h(.70,.34,.055,p.held?-1:at('a',.5)+.7);
  if(p.corners){const c=S/(p.m.length+8),n=p.m.length;[[4,4],[n-3,4],[4,n-3]].forEach(([i,j],z)=>s+=rect(x+i*c-7,y+j*c-7,7*c+14,7*c+14,'none',8,`stroke="${C.coral}" stroke-width="${14*pop(t,at('corners',.3)+z*.15)}"`));const v=pop(t,at('cover'));if(v)s+=circ(x+7.5*c,y+7.5*c,5.4*c*v,C.coral)}
  return s;
});
scene('qr_parts',(t,d,p,at,G)=>{
  let s='';const a=at('msg',.2),b=at('extra',d*.5);const M=p.msg.length;for(let i=0;i<M+p.ecc.length;i++){const m=i<M,v=pop(t,(m?a:b)+(m?i:i-M)*.035),x=110+(i%8)*112,y=640+Math.floor(i/8)*112;if(v)s+=g(`translate(${x+44} ${y+44}) scale(${v})`,rect(-44,-44,88,88,m?C.night:C.coral,10)+txt(0,16,m?p.msg[i]:p.ecc[i-M],{size:m?48:38,fill:C.white}))}
  return s+rect(110,1236,34,34,C.night,0,`opacity="${k(t,a,.2)}"`)+txt(158,1266,'message',{a:'start',size:38,fill:G.fg,o:k(t,a,.2)})+rect(400,1236,34,34,C.coral,0,`opacity="${k(t,b,.2)}"`)+txt(448,1266,'backup numbers',{a:'start',size:38,fill:G.fg,o:k(t,b,.2)});
});
scene('lost_points',(t,d,p,at,G)=>{
  const P=[[170,1130],[416,985],[664,838],[910,692]],l=k(t,at('lose',d*.5),.4),r=k(t,at('redraw',d*.75),.7);let s=line(110,1210,990,1210,G.soft,6)+line(110,1210,110,620,G.soft,6);
  s+=line(170,1130,lerp(170,910,k(t,.2,.8)),lerp(1130,692,k(t,.2,.8)),G.fg,9,`opacity="${1-l}"`);if(r)s+=line(110,1165,lerp(110,980,r),lerp(1165,651,r),C.coral,12);
  P.forEach(([x,y],i)=>{const gone=i===1||i===3;s+=circ(x,y,34*pop(t,.2+i*.18)*(gone?1-l:1),G.fg)+(gone&&l?circ(x,y,34,'none',`stroke="${G.fg}" stroke-width="5" stroke-dasharray="8 12" opacity="${l}"`):'')});
  return s;
});
// --- Benford
const BEN=[30.1,17.6,12.5,9.7,7.9,6.7,5.8,5.1,4.6];
scene('digits',(t,d,p,at,G)=>{
  const u=p.real?1:k(t,at('real'),.9),y0=1190;let s='';for(let i=0;i<9;i++){let v=lerp(11.1,BEN[i],u);if(p.fake)v=lerp(BEN[i],[12,10.5,13,9.5,14,11,12.5,8.5,9][i],k(t,at('fake',.4),.8));
    const h=v*17.5*pop(t,i*.04),x=96+i*100,hot=(i===0&&t>=at('one',at('real')))||(i===8&&t>=at('nine'));s+=rect(x,y0-h,84,h,p.fake?(k(t,at('fake',.4),.8)>.5?C.coral:G.fg):hot?C.coral:G.fg,8)+txt(x+42,y0+58,i+1,{size:52,fill:G.fg,w:800});
    if(p.fake)s+=rect(x-4,y0-BEN[i]*17.5-4,92,8,G.lo,4)}
  if(!p.fake)s+=txt(138,y0-lerp(11.1,30.1,u)*17.5-22,(u>.5?'30%':'11%'),{size:54,fill:G.fg,w:800})+(t>=at('nine')?txt(938,y0-105,'4.6%',{size:46,fill:G.fg,w:800}):'');
  else s+=txt(996,680,'White lines: what real data does',{a:'end',size:32,c:'a',fill:G.fg});
  return s;
});
scene('growth',(t,d,p,at,G)=>{ // steady growth from 100 to 1,000 on a log scale
  const u=k(t,at('go',.3),d-at('go',.3)-.3,lin),v=100*Math.pow(10,u),X=q=>90+900*Math.log10(q/100);let s='';
  for(let i=1;i<10;i++){const a=X(i*100),b=X((i+1)*100),on=Math.floor(v/100)===i||(i===9&&v>=999);s+=rect(a+3,960,b-a-6,170,on?C.coral:i%2?G.fg:G.soft,8)+(i<7?txt((a+b)/2,1070,i,{size:i<4?76:42,fill:on||i%2?G.bg===C.gold?C.white:C.night:G.fg,w:800}):'')}
  return s+path(`M${X(v)-26} 925l26 28l26 -28Z`,C.coral,4,C.coral)+txt(540,850,fmt(v),{size:220,fill:G.fg,w:800})+txt(90,1200,'Time spent on each first digit, at steady growth',{a:'start',size:34,c:'a',fill:G.fg});
});
scene('log_book',(t,d,p,at,G)=>{ // page edges, dirtiest at the front
  let s='';for(let i=0;i<60;i++){const x=110+i*14.4,w=k(t,at('worn',.5)+i*.008,.5),dirt=Math.pow(1-i/60,2.4)*w;s+=rect(x,640-dirt*10*rnd(i),11,540+dirt*16*rnd(i+4),C.white)+rect(x,640,11,540,'#7A4B22',0,`opacity="${dirt*.85}"`)}
  s+=rect(76,610,34,600,C.coral,8)+rect(974,610,34,600,C.coral,8);
  return s+txt(110,1262,'numbers starting with 1',{a:'start',size:36,fill:G.fg})+txt(974,1262,'with 9',{a:'end',size:36,fill:G.fg});
});
