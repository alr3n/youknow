// Venus, Point Nemo, Eratosthenes, Chimborazo, Cecilia Payne
const sun=(x,y,r,t,col=C.gold)=>{let s='';for(let i=0;i<14;i++){const a=i/14*TAU+t*.12;s+=line(x+(r+20)*Math.cos(a),y+(r+20)*Math.sin(a),x+(r+44)*Math.cos(a),y+(r+44)*Math.sin(a),col,10)}return s+circ(x,y,r,col)};
function planet(x,y,r,toSun,flag,col,fcol){ // lit half faces the Sun; the pin marks one spot on the ground
  const dk=arc(x,y,r,toSun+Math.PI/2,toSun+Math.PI*1.5);
  return circ(x,y,r,col)+`<path d="${dk}Z" fill="${C.deep}" opacity=".55"/>`
   +line(x+r*Math.cos(flag),y+r*Math.sin(flag),x+(r+40)*Math.cos(flag),y+(r+40)*Math.sin(flag),fcol,9)+circ(x+(r+44)*Math.cos(flag),y+(r+44)*Math.sin(flag),15,fcol);
}
// Venus seen from above its north side, with the true periods. Nothing is faked:
// the pin points back at the Sun at day 117 because the arithmetic says so.
scene('venus_orbit',(t,d,p,at,G)=>{
  const day=lerp(p.from,p.to,k(t,at('go',.3),at('stop',d-.4)-at('go',.3),lin));
  const X=540,Y=905,R=278,a0=-Math.PI/2,a=a0-TAU*day/224.7,spin=a0+Math.PI+TAU*day/243.02;
  const x=X+R*Math.cos(a),y=Y+R*Math.sin(a);
  let s=circ(X,Y,R,'none',`stroke="${G.soft}" stroke-width="6"`);
  if(day>1)s+=day>=224?circ(X,Y,R,'none',`stroke="${G.lo}" stroke-width="8"`):path(arc(X,Y,R,a0,a),G.lo,8);
  s+=sun(X,Y,118,t)+txt(X,Y+20,fmt(day),{size:92,fill:C.night,w:800})+txt(X,Y+60,'Earth days',{size:29,fill:C.night,c:'a'});
  s+=planet(x,y,60,Math.atan2(Y-y,X-x),spin,'#F0D9A8',C.coral);
  return s;
});
// Why Earth's day needs a little more than one spin (angle exaggerated).
scene('earth_day',(t,d,p,at,G)=>{
  const X=150,Y=905,R=560,th=lerp(-.5,.42,k(t,.2,d-.6,lin)), u=k(t,.2,at('extra',d*.6)-.2,lin), e=k(t,at('extra',d*.6),1.1);
  const x=X+R*Math.cos(th),y=Y+R*Math.sin(th),full=Math.PI-.5;
  const thx=lerp(-.5,.42,clamp((at('extra',d*.6)-.2)/(d-.6)));
  const flag=e>0?lerp(full,Math.PI+th,e):full+TAU*u;
  return path(arc(X,Y,R,-.62,.62),G.soft,6)+sun(X,Y,100,t,C.white)+planet(x,y,92,Math.PI+th,flag,C.sky,C.coral)
   +(e>0?path(arc(x,y,150,full,Math.max(full+.01,lerp(full,Math.PI+th,e))),C.coral,12)+txt(84,1240,'the extra bit',{a:'start',size:46,fill:G.fg,o:e}):txt(84,1240,'one full spin',{a:'start',size:46,fill:G.fg,o:u}));
});
scene('two_days',(t,d,p,at,G)=>{
  const row=(y,n,l,c,q)=>g(`translate(0 ${y})`,rect(96,0,888*n/243*pop(t,q),120,c,18)+txt(126,82,n,{a:'start',size:80,fill:C.night,w:800,o:k(t,q,.2)})+txt(96,170,l,{a:'start',size:38,fill:G.fg,c:'a',o:k(t,q,.2)}));
  return row(620,243,'days: one full spin',C.lilac,at('a',.1))+row(850,225,'days: one trip around the Sun',C.white,at('b',.5))+row(1080,117,'days: sunrise to sunrise',C.coral,at('c'));
});
const NEMO=[[-1.72,'Ducie Island'],[-.62,'Motu Nui'],[1.5,'Maher Island']];
scene('nemo_map',(t,d,p,at,G)=>{
  const X=540,Y=915,R=262,u=k(t,at('land',.4),1.1); let s='';
  for(let i=0;i<4;i++){const q=((t*.16+i/4)%1);s+=circ(X,Y,60+q*430,'none',`stroke="${C.sky}" stroke-width="4" opacity="${.42*(1-q)}"`)}
  if(p.search){const r=R*k(t,.3,at('found',d*.6)-.3,u=>clamp(u+.07*Math.sin(u*18)*(1-u)));s+=circ(X,Y,r,C.sky,`opacity=".22"`)+circ(X,Y,r,'none',`stroke="${C.gold}" stroke-width="8"`)}
  NEMO.forEach(([a,n],i)=>{const x=X+R*Math.cos(a),y=Y+R*Math.sin(a);
    if(!p.search)s+=line(X,Y,lerp(X,x,u),lerp(Y,y,u),C.gold,7,'stroke-dasharray="2 18"');
    const v=p.search?k(t,at('found',d*.6),.3):u;
    s+=circ(x,y,p.search?16:18*v,C.white)+txt(x+(i==1?34:0),y+(i==2?62:i==1?14:-36),n,{a:i==1?'start':'middle',size:38,fill:G.fg,o:v})});
  s+=circ(X,Y,20,C.coral)+circ(X,Y,20+16*Math.abs(Math.sin(t*2.4)),'none',`stroke="${C.coral}" stroke-width="5"`);
  if(!p.search)s+=txt(330,960,'2,688 km',{size:58,fill:C.gold,w:800,o:u});
  return s;
});
scene('nemo_height',(t,d,p,at,G)=>{ // one scale for both distances
  const px=.3,y0=1040,x0=130,w=2688*px,h=408*px,a=k(t,at('up',.4),.7),b=k(t,at('across',d*.6),.9);
  let s=rect(0,y0,1080,900,'#3558C9')+line(0,y0,1080,y0,C.sky,8);
  s+=path(`M${x0+w} ${y0}q30 -34 62 0`,C.white,5,C.white)+txt(x0+w+10,y0+66,'nearest land',{a:'end',size:38});
  s+=circ(x0,y0,18,C.coral)+txt(x0-46,y0+66,'Point Nemo',{a:'start',size:38});
  s+=(a?line(x0,y0-24,x0,lerp(y0-24,y0-h+22,a),C.gold,9):'')+txt(x0+30,y0-46,'about 400 km',{a:'start',size:50,fill:C.gold,w:800,o:a});
  s+=(b?line(x0+20,y0+100,lerp(x0+20,x0+w,b),y0+100,C.white,9):'')+txt(x0+w/2,y0+166,'2,688 km',{size:56,w:800,o:b});
  const ix=lerp(-30,150,k(t,0,at('up',.4)+.5,out))+t*5,iy=y0-h-18;
  s+=g(`translate(${ix} ${iy})`,rect(-22,-12,44,24,C.white,6)+rect(-84,-26,46,52,C.sky,4)+rect(38,-26,46,52,C.sky,4)+line(-38,0,38,0,C.white,6));
  s+=txt(x0+w,640,'Both distances drawn to the same scale',{a:'end',size:32,c:'a',fill:G.fg,o:.8});
  for(let i=0;i<26;i++)s+=circ(rnd(i)*1080,570+rnd(i+50)*390,2+rnd(i+9)*3,C.white,`opacity="${.3+.5*rnd(i+3)}"`);
  return s;
});
scene('nemo_grave',(t,d,p,at,G)=>{
  let s=rect(0,740,1080,1180,'#3558C9')+path('M0 740'+Array.from({length:10},(_,i)=>`q54 ${i%2?-20:20} 108 0`).join(''),C.sky,8);
  const n=p.held?300:Math.round(300*k(t,at('count',.3),at('mir',d*.75)-at('count',.3),out));
  for(let i=0;i<44;i++){const st=at('count',.3)+i*.07,u=p.held?1:k(t,st,1.6,u=>u*u*.4+u*.6);if(u<=0)continue;
    const x=lerp(420+rnd(i)*570,90+rnd(i)*900,u),y=lerp(520,1255-(i%4)*38,u),r=(rnd(i+7)-.5)*160*u;
    s+=g(`translate(${x} ${y}) rotate(${r}) scale(.9)`,i%3?rect(-13,-26,26,52,C.lilac,9)+line(-44,0,44,0,C.lilac,8):path('M-20 26L0 -30L20 26Z',C.white,4,C.white))}
  const m=k(t,at('mir'),1.3);if(m>0)s+=g(`translate(${lerp(760,540,m)} ${lerp(610,960,m)}) rotate(${m*24}) scale(1.7)`,rect(-60,-18,120,36,C.gold,12)+rect(-18,-66,36,132,C.gold,12)+line(-110,0,110,0,C.gold,10))+txt(540,825,p.label||'Mir',{size:60,o:k(t,at('mir')+.9,.3)});
  return s+txt(90,690,(n>=300?'almost 300':n),{a:'start',size:n>=300?88:110,fill:C.gold,w:800});
});
// Parallel sunlight on two sticks. `bend` rolls the ground into a sphere.
scene('two_sticks',(t,d,p,at,G)=>{
  const bend=p.curved?1:k(t,at('bend'),1.2), one=p.one, R=lerp(24000,1100,bend), X=740,Y=1060, ang=lerp(410/24000,.36,bend);
  const S=a=>[X-R*Math.sin(a),Y+R-R*Math.cos(a)], L=150; let s='';
  for(let i=0;i<9;i++){const x=80+i*115,y1=590+((t*150+i*37)%90);s+=line(x,585,x,y1+240,C.white,7,`opacity=".65" stroke-dasharray="40 26" stroke-dashoffset="${-t*140}"`)}
  s+=circ(X,Y+R,R,C.night)+circ(X,Y+R,R-14,'#FFE6A6');
  // Syene: a well, no shadow
  s+=rect(X-26,Y-4,52,96,C.night,6)+rect(X-13,Y-4,26,96,C.gold,4)+txt(X,Y-26,'Syene',{size:42,fill:G.fg});
  if(!one){const a=ang,[x,y]=S(a),tx=x-L*Math.sin(a),ty=y-L*Math.cos(a);
    const v=k(t,at('stick',0),.4); // shadow runs from the foot of the stick to where the vertical ray lands
    let lo=a,hi=a+.6;for(let i=0;i<24;i++){const m=(lo+hi)/2;X-R*Math.sin(m)>tx?lo=m:hi=m}
    if(bend>.03)s+=path(`M${x} ${y}`+[.25,.5,.75,1].map(q=>{const [a1,b1]=S(lerp(a,lo,q));return `L${a1} ${b1}`}).join(''),C.coral,24,'none',`opacity="${v}"`)+line(tx,ty,tx,S(lo)[1],C.white,6,`opacity="${v}" stroke-dasharray="4 14"`);
    s+=line(x,y,lerp(x,tx,v),lerp(y,ty,v),C.night,18);
    s+=txt(tx,ty-30,'Alexandria',{size:42,fill:G.fg,o:v});
    if(p.angle){const q=k(t,at('angle',.5),.4);s+=path(arc(tx,ty,74,Math.PI/2-a,Math.PI/2),C.white,8,'none',`opacity="${q}"`)+txt(tx+70,ty+52,'7.2°',{a:'start',size:64,fill:G.fg,w:800,o:q})}
    if(bend>.5)s+=txt(996,1262,'Angle enlarged so you can see it',{a:'end',size:30,c:'a',fill:C.night});
  }
  return s;
});
scene('fifty',(t,d,p,at,G)=>{
  const X=540,Y=905,R=300,u=k(t,at('times',d*.5),at('total',d*.8)-at('times',d*.5),lin),n=Math.max(1,Math.round(50*u)); let s=circ(X,Y,R,G.soft);
  for(let i=0;i<n;i++){const a=-Math.PI/2+i*TAU/50;s+=`<path d="M${X} ${Y}L${X+R*Math.cos(a)} ${Y+R*Math.sin(a)}A${R} ${R} 0 0 1 ${X+R*Math.cos(a+TAU/50-.012)} ${Y+R*Math.sin(a+TAU/50-.012)}Z" fill="${i?C.night:C.coral}"/>`}
  return s+circ(X,Y,186,G.bg)+txt(X,Y+14,fmt(5000*n),{size:94,fill:G.fg,w:800})+txt(X,Y+66,'stadia',{size:42,fill:G.fg,c:'a'});
});
scene('estimate',(t,d,p,at,G)=>{ // circumference range against the real value
  const x=v=>120+(v-22000)/(30000-22000)*840,y=930,u=k(t,at('range',.6),1); let s=line(120,y,960,y,G.soft,16);
  s+=line(x(24000),y,lerp(x(24000),x(29000),u),y,C.night,40)+line(x(24860),y-110,x(24860),y+60,C.coral,12);
  return s+txt(x(24860),y-136,'Actual size',{size:48,fill:G.fg})+txt(x(24000)-20,y+118,'24,000 mi',{a:'start',size:42,fill:G.fg,o:u})+txt(x(29000)+20,y+118,'29,000 mi',{a:'end',size:42,fill:G.fg,o:u})+txt(120,y+200,'His answer, by how long you think a stadion was',{a:'start',size:34,c:'a',fill:G.fg,o:u});
});
const peak=(x,y,w,h,f,cap)=>`<path d="M${x-w/2} ${y}L${x} ${y-h}L${x+w/2} ${y}Z" fill="${f}"/>`+(cap?`<path d="M${x} ${y-h}l${w*.13} ${h*.26}l${-w*.07} ${-h*.05}l${-w*.06} ${h*.07}l${-w*.06} ${-h*.07}l${-w*.07} ${h*.05}Z" fill="#fff"/>`:'');
scene('sea_level',(t,d,p,at,G)=>{
  const K=.062,y0=1200,a=pop(t,at('a',0)),b=pop(t,at('b')),e=8849*K,c=6268*K;
  return peak(330,y0,430,e*a,C.night,1)+txt(330,y0-e*a-28,'8,849 m',{size:58,fill:G.fg,w:800,o:a>.5?1:0})+txt(330,y0+62,'Everest',{size:42,fill:G.fg})
   +(b?peak(760,y0,430,c*b,C.coral,1)+txt(760,y0-c*b-28,'6,268 m',{size:58,fill:G.fg,w:800})+txt(760,y0+62,'Chimborazo',{size:42,fill:G.fg}):'')+line(60,y0,1020,y0,G.fg,8);
});
scene('bulge',(t,d,p,at,G)=>{ // cross-section, bulge and mountains exaggerated
  const X=430,Y=905,u=p.done?1:k(t,at('spin',.4),1.4),rx=lerp(272,312,u),ry=lerp(272,238,u); let s='';
  s+=`<clipPath id="e"><ellipse cx="${X}" cy="${Y}" rx="${rx}" ry="${ry}"/></clipPath><ellipse cx="${X}" cy="${Y}" rx="${rx}" ry="${ry}" fill="#3558C9"/>`;
  s+=`<g clip-path="url(#e)">`+[0,1,2,3,4,5].map(i=>{const q=((t*.22+i/6)%1)*2-1;return `<ellipse cx="${X}" cy="${Y}" rx="${Math.abs(q)*rx}" ry="${ry}" fill="none" stroke="${C.sky}" stroke-width="5" opacity=".45"/>`}).join('')+`</g>`;
  if(!p.mountains)s+=path(`M${X-90} ${Y-ry-46}a90 26 0 0 0 180 0`,C.gold,10)+path(`M${X+90} ${Y-ry-46}l-26 -4m26 4l-2 28`,C.gold,10);
  if(p.gap){const q=k(t,at('gap'),.5);s+=circ(X,Y,238,'none',`stroke="${C.white}" stroke-width="5" stroke-dasharray="4 16" opacity="${q}"`)+(q?line(X+238,Y,X+lerp(238,rx,q),Y,C.coral,16):'')+txt(X+rx+24,Y+18,'21 km',{a:'start',size:54,fill:C.coral,w:800,o:q})}
  if(p.mountains){const m=(lat,h,col,name,val,c0,right)=>{const v=k(t,c0,.6),a=-lat*Math.PI/180,ex=rx*Math.cos(a),ey=ry*Math.sin(a),r=Math.hypot(ex,ey),A=Math.atan2(ey,ex),sx=X+ex,sy=Y+ey;
      return g(`translate(${sx} ${sy}) rotate(${A*180/Math.PI+90})`,peak(0,8,h*1.3,h*pop(t,c0),col,1))+line(X,Y,lerp(X,sx+h*Math.cos(A),v),lerp(Y,sy+h*Math.sin(A),v),col,8)};
    s+=m(28,74,C.white,'','',at('a',0))+m(-1.5,56,C.gold,'','',at('b',.5));
    s+=txt(760,712,'Everest',{a:'start',size:44,o:k(t,at('a',0),.3)})+txt(776,1010,'Chimborazo',{a:'start',size:44,fill:C.gold,o:k(t,at('b',.5),.3)})+circ(X,Y,14,C.coral)
     +txt(X-28,Y+14,'center',{a:'end',size:34,c:'a'})}
  return s+txt(84,1262,'Shape exaggerated',{a:'start',size:30,c:'a',fill:G.fg,o:.8});
});
scene('three_peaks',(t,d,p,at,G)=>{
  const q=(x,c,n,l,c0)=>{const v=pop(t,at(c0,0));return peak(x,1100,270,330*v,c,1)+txt(x,1160,n,{size:42,fill:G.fg,o:v>.5?1:0})+txt(x,1208,l,{size:32,c:'a',fill:G.fg,o:v>.5?1:0})};
  return q(216,C.night,'Everest','from sea level','a')+q(540,C.coral,'Chimborazo','from the center','b')+q(864,'#3558C9','Mauna Kea','from its base','c')+line(60,1100,1020,1100,G.fg,8);
});
scene('base_to_peak',(t,d,p,at,G)=>{
  const K=.055,sea=930,a=pop(t,at('a',.2)),h=10210*K,up=4207*K;
  return rect(0,sea,1080,990,'#3558C9')+peak(540,sea+(h-up),620,h*a,C.coral,0)+rect(0,sea,1080,h-up+400,'#3558C9',0,'opacity=".45"')+line(0,sea,1080,sea,C.sky,8)
    +txt(84,sea-24,'sea level',{a:'start',size:38,fill:G.fg})+(a?line(930,sea+h-up,930,lerp(sea+h-up,sea-up,a),C.white,8):'')+txt(996,sea-up-30,'10,210 m',{a:'end',size:62,w:800,o:k(t,at('a',.2)+.3,.3)});
});
// --- Starlight
const HUE=['#7B4BFF','#3F6BFF','#27B4FF','#2BD58B','#C9E04A','#FFC22E','#FF8A3C','#FF4F45'];
scene('spectrum',(t,d,p,at,G)=>{
  const x0=84,w=912,y=700,h=330,X=nm=>x0+(nm-390)/(700-390)*w; // Balmer lines at true wavelengths
  let s=`<linearGradient id="sp">${HUE.map((c,i)=>`<stop offset="${i/7}" stop-color="${c}"/>`).join('')}</linearGradient>`+rect(x0,y,w*k(t,.0,.7),h,'url(#sp)',14);
  [[430.8,3],[438.4,3],[495.8,3],[517,4],[527,4],[589.3,6]].forEach(([n,q],i)=>s+=rect(X(n),y,q,h*k(t,.7+i*.07,.3),C.deep));
  [410.2,434,486.1,656.3].forEach((n,i)=>{const v=k(t,at('lines',1)+i*.16,.35);s+=rect(X(n)-7,y,14,h*v,C.deep)+circ(X(n),y+h+34,13*v,C.white)});
  const v=k(t,at('lines',1)+.6,.3);
  return s+txt(84,y+h+110,'Hydrogen leaves these four marks',{a:'start',size:46,fill:G.fg,o:v});
});
scene('star_mix',(t,d,p,at,G)=>{
  const X=540,Y=905,R=300,sw=p.held?1:p.after?k(t,at('switch',d*.4),1.1):0; let s=circ(X,Y,R+18+6*Math.sin(t*3),C.gold,'opacity=".35"')+circ(X,Y,R,C.gold); const N=150;
  for(let i=0;i<N;i++){const r=R*.93*Math.sqrt((i+.5)/N),a=i*2.39996+t*.08,q=rnd(i+2);
    const early=q<.4?'#8A5A3C':q<.7?'#6E7391':C.coral, late=q<.74?C.white:q<.98?C.night:'#8A5A3C';
    s+=circ(X+r*Math.cos(a),Y+r*Math.sin(a),12,rnd(i+80)<sw?late:early)}
  const lab=(x,c,n,o)=>circ(x,1262,14,c,c===C.night?`stroke="${C.gold}" stroke-width="4"`:'')+txt(x+26,1275,n,{a:'start',size:36,fill:G.fg,o});
  return s+(sw<.5?lab(250,'#8A5A3C','iron',1)+lab(430,'#6E7391','silicon',1)+lab(650,C.coral,'and the rest',1):lab(330,C.white,'hydrogen',1)+lab(610,C.night,'helium',1));
});
scene('thesis',(t,d,p,at,G)=>{
  let s=g('translate(540 900) rotate(-3)',rect(-330,-330,660,690,C.white,10)+[0,1,2].map(i=>rect(-270,-262+i*44,[540,500,380][i],14,'#D9D4F5',7)).join('')
   +g('translate(0 0)',txt(-270,10,'“almost certainly',{a:'start',size:70,fill:C.night,w:800,ls:'-.03em',o:k(t,at('quote',.5),.25)})+txt(-270,86,'not real”',{a:'start',size:70,fill:C.night,w:800,ls:'-.03em',o:k(t,at('quote',.5)+.45,.25)}))
   +path('M-268 112q130 -16 270 2',C.coral,12,'none',`stroke-dasharray="300" stroke-dashoffset="${300*(1-k(t,at('quote',.5)+.9,.5))}"`)
   +[0,1,2].map(i=>rect(-270,190+i*44,[520,540,300][i],14,'#D9D4F5',7)).join(''));
  return s;
});
scene('years',(t,d,p,at,G)=>{
  const y=880,x=v=>170+(v-p.a[0])/(p.b[0]-p.a[0])*740,u=k(t,at('b',1),.8); 
  const pt=(X,yr,who,what,v,c)=>circ(X,y,34*v,c)+txt(X,y-74,yr,{size:92,fill:G.fg,w:800,o:v})+txt(X,y+100,who,{size:48,fill:G.fg,o:v})+txt(X,y+152,what,{size:35,c:'a',fill:G.fg,o:v});
  return line(170,y,lerp(170,910,u),y,G.fg,10)+pt(230,p.a[0],p.a[1],p.a[2],pop(t,at('a',0)),C.coral)+pt(850,p.b[0],p.b[1],p.b[2],pop(t,at('b',1)+.6),G.fg);
});
