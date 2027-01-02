let AU=0,BELL=1,FB={o:1},GZ=[0,0],IR=['#4a2013','#b25a1e','#ffc25a'],HOLD=1.15,LASH=1;

const W=1920,H=1080,TAU=Math.PI*2,INK='#1b1518',cv=document.getElementById('c'),G=cv.getContext('2d');
const rng=s=>()=>{s|=0;s=s+0x6D2B79F5|0;let t=Math.imul(s^s>>>15,1|s);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296};
const cl=(x,a=0,b=1)=>Math.max(a,Math.min(b,x)),L=(a,b,t)=>a+(b-a)*t,sm=t=>{t=cl(t);return t*t*(3-2*t)},seg=(t,a,b)=>cl((t-a)/(b-a));
const hex=h=>[1,3,5].map(i=>parseInt(h.slice(i,i+2),16)),mix=(a,b,t)=>{a=hex(a);b=hex(b);return'#'+a.map((v,i)=>Math.round(L(v,b[i],t)).toString(16).padStart(2,'0')).join('')};
const mk=(w=W,h=H)=>{const c=document.createElement('canvas');c.width=w;c.height=h;return c};
function smooth(g,p,closed){const n=p.length,at=i=>closed?p[(i+n)%n]:p[cl(i,0,n-1)];g.moveTo(...p[0]);
 for(let i=0;i<(closed?n:n-1);i++){const a=at(i-1),b=at(i),c=at(i+1),d=at(i+2);g.bezierCurveTo(b[0]+(c[0]-a[0])/6,b[1]+(c[1]-a[1])/6,c[0]-(d[0]-b[0])/6,c[1]-(d[1]-b[1])/6,c[0],c[1])}if(closed)g.closePath()}
function poly(g,p){g.beginPath();p.forEach((q,i)=>i?g.lineTo(...q):g.moveTo(...q));g.closePath()}
function blob(g,p,fill,lw=0,sharp){if(sharp)poly(g,p);else{g.beginPath();smooth(g,p,true)}g.fillStyle=fill;g.fill();if(lw){g.lineWidth=lw;g.strokeStyle=INK;g.lineJoin='round';g.stroke()}}
// trait d'encre à épaisseur variable
function ink(g,p,w,col=INK,a=.12){const q=[];for(let i=0;i<p.length-1;i++){const A=p[Math.max(0,i-1)],B=p[i],C=p[i+1],D=p[Math.min(p.length-1,i+2)];for(let k=0;k<10;k++){const t=k/10,t2=t*t,t3=t2*t;q.push([0,1].map(j=>.5*(2*B[j]+(C[j]-A[j])*t+(2*A[j]-5*B[j]+4*C[j]-D[j])*t2+(3*B[j]-A[j]-3*C[j]+D[j])*t3)))}}q.push(p[p.length-1]);
 const l=[],r=[];q.forEach((b,i)=>{const A=q[Math.max(0,i-1)],C=q[Math.min(q.length-1,i+1)],dx=C[0]-A[0],dy=C[1]-A[1],d=Math.hypot(dx,dy)||1,u=i/(q.length-1),h=w/2*(a+(1-a)*Math.sin(Math.PI*Math.pow(u,.8)));l.push([b[0]-dy/d*h,b[1]+dx/d*h]);r.unshift([b[0]+dy/d*h,b[1]-dx/d*h])});poly(g,l.concat(r));g.fillStyle=col;g.fill()}
function glow(g,x,y,r,c,a){const q=g.createRadialGradient(x,y,0,x,y,r);q.addColorStop(0,c);q.addColorStop(1,c+'00');g.save();g.globalAlpha*=a;g.fillStyle=q;g.fillRect(x-r,y-r,2*r,2*r);g.restore()}
// roche peinte : facettes, coups de pinceau, fissures
function rock(g,p,top,bot,seed,n,det=1){const R=rng(seed),xs=p.map(q=>q[0]),ys=p.map(q=>q[1]),x0=Math.min(...xs),x1=Math.max(...xs),y0=Math.min(...ys),y1=Math.max(...ys);g.save();poly(g,p);const q=g.createLinearGradient(0,y0,0,y1);q.addColorStop(0,top);q.addColorStop(1,bot);g.fillStyle=q;g.fill();g.clip();
 for(let i=0;i<n;i++){const x=L(x0,x1,R()),y=L(y0,y1,R()),w=(15+R()*70)*det,h=(30+R()*190)*det,s=(R()-.5)*50*det;poly(g,[[x,y],[x+w*.6,y+R()*26],[x+w+s,y+h],[x+s-w*.2,y+h*.8]]);g.fillStyle=R()<.45?'#ffe2b4':'#21172b';g.globalAlpha=.03+R()*.085;g.fill()}
 for(let i=0;i<n*1.5;i++){const x=L(x0,x1,R()),y=L(y0,y1,R()),l=(10+R()*60)*det;g.globalAlpha=.05+R()*.12;g.strokeStyle=R()<.4?'#ffdcae':'#1d1424';g.lineWidth=1+R()*4*det;g.beginPath();g.moveTo(x,y);g.lineTo(x+(R()-.5)*18,y+l);g.stroke()}
 g.globalAlpha=.5;for(let i=0;i<n/12;i++){let x=L(x0,x1,R()),y=L(y0,y1,R());const c=[[x,y]];for(let k=0;k<4;k++)c.push([x+=(R()-.5)*44*det,y+=(14+R()*46)*det]);ink(g,c,3.4*det)}
 g.restore()}
function sky(g,a,b,c){const q=g.createLinearGradient(0,0,0,H);q.addColorStop(0,a);q.addColorStop(.55,b);q.addColorStop(1,c);g.fillStyle=q;g.fillRect(-300,-300,W+600,H+600)}
function cloud(g,x,y,s,c,a,seed){const R=rng(seed);g.save();g.globalAlpha=a*1.5;g.filter='blur(11px)';for(let i=0;i<26;i++){const u=i/25-.5;g.fillStyle=c;g.beginPath();g.ellipse(x+u*s*2.2,y-(1-4*u*u)*s*.22*R(),s*(.12+.2*R()),s*(.02+.05*R()),0,0,TAU);g.fill()}g.restore()}
/* ---------- PLAN 1 ---------- */
let LY=[];
function house(g,x,y,w,h,R,f,side){const haze=c=>mix(c,'#d9b79c',f),wall=haze(['#8d6a55','#a57f60','#77594f','#b08b68'][R()*4|0]);g.fillStyle=wall;g.fillRect(x,y-h,w,h);g.fillStyle=INK;g.globalAlpha=.3;g.fillRect(side>0?x:x+w*.62,y-h,w*.38,h);g.globalAlpha=1;
 blob(g,[[x-w*.13,y-h],[x+w*.14,y-h-w*.36],[x+w*.84,y-h-w*.38],[x+w*1.13,y-h]],haze(['#55424e','#8a4030','#44525c'][R()*3|0]),2.2*(1-f),true);
 g.strokeStyle=INK;g.globalAlpha=.7*(1-f);g.lineWidth=2;g.strokeRect(x,y-h,w,h);for(let k=1;k<6;k++){g.globalAlpha=.22*(1-f);g.beginPath();g.moveTo(x+w*k/6,y-h-w*.34);g.lineTo(x+w*(k/6*1.2-.1),y-h);g.stroke()}g.globalAlpha=1;
 const nx=Math.max(1,w/26|0),ny=Math.max(1,h/36|0);for(let i=0;i<nx;i++)for(let j=0;j<ny;j++){const lit=R()<.55,wx=x+(i+.5)*w/nx-5,wy=y-h+(j+.5)*h/ny-9;g.fillStyle=lit?'#ffd584':haze('#33293a');g.fillRect(wx,wy,10,17);if(lit)glow(g,wx+5,wy+8,24,'#ffae4a',.4);g.fillStyle=haze('#3b2a2a');g.fillRect(wx-2,wy+17,14,3)}
 g.fillStyle=haze('#47342f');for(let k=0;k<3;k++)g.fillRect(x+w*k*.45,y,5,24)}
function buildA(){const pal=[['#dcb9a0','#c9a79c'],['#bf9684','#a98a8d'],['#906a63','#6f5b6b'],['#5b4148','#3a3044'],['#2b2029','#17131f']];
 for(let i=0;i<5;i++){const c=mk(2400,1700),g=c.getContext('2d'),R=rng(40+i),f=[.72,.5,.25,.06,0][i],gap=[330,440,590,800,1010][i],hh=[520,380,230,80,-60][i];
  for(const s of[-1,1]){const e=[];for(let y=hh;y<=1760;y+=46+R()*40)e.push([1200+s*(gap+(R()-.5)*100-(y-hh)*.17+(y<hh+130?(hh+130-y)*1.1:0)),y]);const out=1200+s*1300,p=[[out,hh-120],...e,[out,1760]];rock(g,p,...pal[i],70+i*9+s,[90,160,260,330,220][i],[.6,.8,1,1.3,1.8][i]);
   if(i>2)ink(g,e,i==4?10:5);else{g.globalAlpha=.35;ink(g,e,3);g.globalAlpha=1}
   if(i>0&&i<4)for(let k=0;k<[0,15,15,9][i];k++){const q=e[2+(R()*(e.length-9)|0)],w=(34+R()*40)*[0,.75,1.15,1.8][i],h=w*(.9+R()*.9);house(g,s<0?q[0]-w*.7-R()*130*i:q[0]-w*.3+R()*130*i,q[1]+30,w,h,R,f,s)}}
  if(i>0&&i<4)for(let k=0;k<2;k++){const y=[0,800,930,1120][i]+k*210,x0=1200-gap+60,x1=1200+gap-60,sag=50+30*i,pt=u=>[L(x0,x1,u),y+sag*4*u*(1-u)];g.strokeStyle=mix(INK,'#d9b79c',f);g.lineWidth=[0,3,5,8][i];g.beginPath();for(let u=0;u<=1;u+=.02)g.lineTo(...pt(u));g.stroke();g.lineWidth/=2.4;g.beginPath();for(let u=0;u<=1;u+=.02){const q=pt(u);g.lineTo(q[0],q[1]-20*i)}g.stroke();for(let u=0;u<=1;u+=.025){const q=pt(u);g.beginPath();g.moveTo(...q);g.lineTo(q[0],q[1]-20*i);g.stroke()}
   for(let u=.12;u<.95;u+=.19){const q=pt(u);glow(g,q[0],q[1]+10,26*i,'#ffb04e',.7);g.fillStyle='#ffe1a0';g.beginPath();g.ellipse(q[0],q[1]+10,3*i,4*i,0,0,TAU);g.fill()}}
  LY.push(c)}
 // cloche
 const c=mk(900,1000),g=c.getContext('2d'),X=450,prof=[[95,120],[128,170],[146,260],[165,400],[196,540],[246,660],[292,716]],pr=prof.map(q=>[X+q[0],q[1]]),pl=prof.map(q=>[X-q[0],q[1]]).reverse();
 g.beginPath();smooth(g,pl);for(const q of[[X-60,98],[X+60,98]])g.lineTo(...q);g.lineTo(...pr[0]);{const p=pr;for(let i=1;i<p.length;i++)g.lineTo(...p[i])}g.ellipse(X,716,292,44,0,0,Math.PI);g.closePath();
 const q=g.createLinearGradient(X-290,0,X+290,0);[[0,'#4a2f2b'],[.18,'#8a5630'],[.34,'#e0a650'],[.42,'#ffe0a0'],[.52,'#c38440'],[.75,'#6d4532'],[1,'#33232b']].forEach(s=>q.addColorStop(...s));g.fillStyle=q;g.fill();g.save();g.clip();const R=rng(5);
 for(let i=0;i<420;i++){const y=100+R()*660,x=X+(R()-.5)*600;g.globalAlpha=.04+R()*.13;g.fillStyle=['#5fa08c','#2a1a20','#ffd89a'][R()*3|0];g.beginPath();g.ellipse(x,y,2+R()*9,8+R()*50,0,0,TAU);g.fill()}
 g.globalAlpha=1;const band=(y,w,t,col)=>{g.strokeStyle=col;g.lineWidth=t;g.beginPath();g.ellipse(X,y,w,w*.15,0,0,Math.PI);g.stroke()};[[190,136],[222,142],[420,172],[450,178],[610,226],[690,284]].forEach(b=>{band(b[1]?b[0]:0,b[1],9,'#3a241f');band(b[0]-5,b[1],3,'#ffd896')});
 for(let k=-5;k<=5;k++){const a=k/6*1.45,x=X+Math.sin(a)*160,y=300+Math.cos(a)*24;g.save();g.translate(x,y);g.scale(Math.cos(a),1);g.strokeStyle='#3a241f';g.lineWidth=5;for(const r of[9,20,31]){g.beginPath();g.arc(0,20,r,0,TAU);g.stroke()}g.restore();const x2=X+Math.sin(a)*203,y2=505+Math.cos(a)*28;g.save();g.translate(x2,y2);g.scale(Math.cos(a),1);poly(g,[[0,0],[16,32],[0,64],[-16,32]]);g.stroke();g.restore()}g.restore();
 g.strokeStyle=INK;g.lineWidth=5;g.stroke();g.fillStyle='#1e1519';g.beginPath();g.ellipse(X,716,292,44,0,0,TAU);g.fill();g.strokeStyle='#e8b162';g.lineWidth=6;g.beginPath();g.ellipse(X,716,292,44,0,0,Math.PI);g.stroke();g.strokeStyle=INK;g.lineWidth=14;g.beginPath();g.arc(X,80,34,0,TAU);g.stroke();g.strokeStyle='#96683a';g.lineWidth=6;g.stroke();LY.bell=c}
function planA(g,t){const u=AU,cam=L(-130,110,u),z=L(1.0,1.09,u);g.save();g.translate(W/2,H/2);g.scale(z,z);g.translate(-W/2,-H/2);sky(g,'#7f9cae','#f0c79c','#ffe7bd');glow(g,1130,500,760,'#fff0c2',.95);
 cloud(g,500-t*9,210,420,'#fff0da',.34,3);cloud(g,1500-t*6,300,360,'#ffe3c4',.4,8);cloud(g,1000-t*12,120,300,'#eed9cf',.3,5);
 const lay=(i,d)=>g.drawImage(LY[i],-240,-260-cam*d);const mist=(y,a,s)=>{for(let k=0;k<5;k++){g.save();g.translate((k*520+t*s*26)%2600-350,y-cam*.5);g.scale(1,.22);glow(g,0,0,430,'#ffe6c6',a);g.restore()}};
 lay(0,.25);mist(700,.5,1);lay(1,.5);mist(840,.42,-1);
 // rayons
 g.save();g.globalCompositeOperation='screen';for(let k=0;k<7;k++){const a=-.1+k*.19+Math.sin(t*.4+k)*.02+Math.PI/2-.45;poly(g,[[1130,420],[1130+Math.cos(a)*1400,420+Math.sin(a)*1400],[1130+Math.cos(a+.06)*1400,420+Math.sin(a+.06)*1400]]);g.globalAlpha=.07;g.fillStyle='#ffdca0';g.fill()}g.restore();
 // oiseaux
 const T=Math.floor(t*12)/12;for(let k=0;k<11;k++){const x=430+k*57+T*88+Math.sin(k*9)*60,y=390-T*20+Math.cos(k*5)*80-cam*.3,f=Math.sin(T*15+k*1.7),s=10+k%3*4;ink(g,[[x-s*2,y-f*s],[x-s*.8,y-s*.5-f*3],[x,y]],4,'#40303a',.3);ink(g,[[x,y],[x+s*.8,y-s*.5-f*3],[x+s*2,y-f*s]],4,'#40303a',.3)}
 lay(2,.8);
 // poutre, cloche
 const by=20-cam*.95;g.save();rock(g,[[250,by+90],[1670,by+70],[1690,by+150],[240,by+172]],'#6e4a3b','#35252b',9,60,.6);ink(g,[[250,by+172],[960,by+163],[1680,by+150]],8);ink(g,[[250,by+90],[960,by+80],[1670,by+70]],5);g.restore();
 const vib=Math.sin(t*TAU*9)*1.5;g.strokeStyle=INK;g.lineWidth=20;g.beginPath();g.moveTo(960,by+110);g.lineTo(960,by+250);g.stroke();g.strokeStyle='#8f6238';g.lineWidth=9;g.stroke();g.save();g.translate(960,by+160);g.rotate(Math.sin(t*1.5)*.016);g.drawImage(LY.bell,-405+vib,0,810,900);
 g.restore();
 for(let k=0;k<5;k++){const q=((t*.55+k/5)%1),r=280+q*720,y=by+810+q*60;g.save();g.globalAlpha=(1-q)*.6*cl(q*8)*BELL;const P=[];for(let a=0;a<=TAU+.01;a+=TAU/50)P.push([960+Math.cos(a)*(r+Math.sin(a*9+T*9+k)*5),y+Math.sin(a)*(r*.17+Math.sin(a*7+T*7)*3)]);g.strokeStyle='#fff3d2';g.lineWidth=5*(1-q)+1.5;g.beginPath();smooth(g,P);g.stroke();g.restore()}
 mist(1010,.45,2);lay(3,1.25);mist(1140,.35,-3);g.save();g.translate(W/2,0);g.scale(L(1,1.08,u),1);g.translate(-W/2,0);lay(4,1.9);g.restore();
 const R=rng(7);for(let k=0;k<60;k++){const x=(R()*W+t*(8+R()*26))%W,y=(R()*H+Math.sin(t+k)*18);g.globalAlpha=.25+R()*.45;g.fillStyle='#ffe9b8';g.beginPath();g.arc(x,y,1+R()*2.4,0,TAU);g.fill()}g.globalAlpha=1;g.restore()}
/* ---------- PLAN 2 ---------- */
let BGB;
function buildB(){BGB=mk(2200,1300);const g=BGB.getContext('2d');g.save();g.translate(140,110);sky(g,'#6b8796','#e0b48c','#a8735a');glow(g,1500,300,800,'#ffe9b4',.95);g.restore();rock(g,[[0,0],[560,0],[650,300],[520,650],[700,1000],[640,1300],[0,1300]],'#7a564f','#433445',3,150,2);rock(g,[[1750,520],[2200,330],[2200,1300],[1480,1300],[1600,860]],'#a8786a','#614958',4,90,1.6);const c=mk(2200,1300),h=c.getContext('2d');h.filter='blur(15px)';h.drawImage(BGB,0,0);const R=rng(3);h.filter='blur(5px)';for(let i=0;i<22;i++)glow(h,R()*2200,R()*1000,18+R()*60,'#ffd68c',.22);BGB=c}
function eye(g,cx,cy,w,h,o,ir,far){const up=x=>cy+h*.35-(h*.95)*o*(1-Math.pow(Math.abs(x)*.98,2.3))+(1-o)*h*.22*(1-x*x),lo=x=>cy+h*.35+h*.24*(1-x*x)*(o*.6+.4),P=[],Q=[];for(let x=-1;x<=1.01;x+=.125){P.push([cx+x*w/2,up(x)-(far?0:x*3)]);Q.unshift([cx+x*w/2,Math.max(up(x),lo(x))])}
 if(o>.06){g.save();g.beginPath();smooth(g,P.concat(Q),true);g.fillStyle='#fbf3e6';g.fill();g.clip();const ix=cx+(far?3:7)+GZ[0],iy=cy-h*.07+GZ[1],rx=w*.235*(far?1.22:1),ry=h*.48;const q=g.createLinearGradient(0,iy-ry,0,iy+ry);q.addColorStop(0,IR[0]);q.addColorStop(.5,IR[1]);q.addColorStop(1,IR[2]);g.fillStyle=q;g.beginPath();g.ellipse(ix,iy,rx,ry,0,0,TAU);g.fill();g.lineWidth=5;g.strokeStyle='#2b130f';g.stroke();g.strokeStyle='#ffdb86';g.globalAlpha=.55;g.lineWidth=2;for(let a=.3;a<2.9;a+=.26){g.beginPath();g.moveTo(ix+Math.cos(a)*rx*.5,iy+Math.sin(a)*ry*.5);g.lineTo(ix+Math.cos(a)*rx*.84,iy+Math.sin(a)*ry*.84);g.stroke()}g.globalAlpha=1;g.fillStyle='#1c0c0e';g.beginPath();g.ellipse(ix,iy,rx*ir,ry*ir,0,0,TAU);g.fill();g.fillStyle='#4c2a33';g.globalAlpha=.42;g.fillRect(cx-w,cy-h*1.2,w*2,h*.78);g.globalAlpha=1;g.fillStyle='#fff';g.beginPath();g.ellipse(ix+rx*.38,iy-ry*.38,rx*.27,ry*.2,-.3,0,TAU);g.fill();g.beginPath();g.arc(ix-rx*.42,iy+ry*.42,rx*.12,0,TAU);g.fill();g.restore()}
 const n=P.length,lid=P.map((p,i)=>[p[0],p[1]-2]),out=far?lid[n-1]:lid[0],d=far?1:-1;ink(g,lid,15,INK,.35);ink(g,[lid[far?n-3:2],out,[out[0]+d*15,out[1]-5+(1-o)*12]],11);if(LASH)ink(g,[[out[0]-d*16,out[1]-4],[out[0]+d*12,out[1]-17+(1-o)*20]],7);if(o>.3){ink(g,P.slice(2,-2).map(p=>[p[0],p[1]-17]),4.5,'#7a3f31');ink(g,Q.slice(3,-4).map(p=>[p[0],p[1]+2]),4,'#6a3530')}}
function planB(g,t){const T=Math.floor(t*12)/12,z=FB.z||1,sh=FB.sh||0;g.save();g.translate(W/2+Math.sin(t*70)*sh,H/2+Math.cos(t*61)*sh);g.scale(z,z);g.translate(-W/2-30,-H/2+10);g.drawImage(BGB,-170-t*16,-110);
 const wv=(k,a=1)=>Math.sin(T*7.5-k)*a,skin='#d99a72',shd='#a8604f',o=FB.o,br=Math.sin(t*2.2)*4,wide=FB.wide||0;
 // écharpe au vent
 const tail=(ox,oy,k,w,c)=>{const a=[],b=[];for(let i=0;i<=8;i++){const u=i/8,x=ox-u*700,y=oy-u*110+Math.sin(u*6-T*8+k)*u*80;a.push([x,y-w*(1-u*.25)/2]);b.unshift([x+10,y+w*(1-u*.25)/2+wv(u*9+k,10)*u])}blob(g,a.concat(b),c,7);g.save();g.beginPath();smooth(g,a.concat(b),true);g.clip();ink(g,b.slice().reverse().map(p=>[p[0],p[1]-16]),58,'#93361f');ink(g,a.map(p=>[p[0],p[1]+15]),12,'#ffb36a');ink(g,a.map((p,i)=>[p[0],L(p[1],b[8-i][1],.5)]),6,'#6e2318');g.restore()};tail(800,890,1.6,110,'#b54a23');tail(790,850,0,140,'#d2622a');
 g.save();g.translate(0,br);
 // cheveux arrière
 blob(g,[[720,300],[655,440],[640+wv(1,7),600],[600+wv(2,16),735],[690,690],[690+wv(2,8),790],[780,735],[880,760],[1000,500],[1050,250],[880,170]],'#1d181f',6);
 // buste et cou
 blob(g,[[835,700],[830,860],[700,960],[480,1040],[400,1300],[1480,1300],[1400,1030],[1180,950],[1060,860],[1045,720]],skin,7);
 blob(g,[[830,735],[828,850],[960,850],[1052,800],[1040,730],[960,790]],shd);
 blob(g,[[520,1010],[400,1060],[330,1300],[1560,1300],[1470,1050],[1330,990],[960,1120]],'#35313a',7);
 // écharpe autour du cou
 const sc=[[735,800],[700,880],[740,985],[900,1060],[1090,1050],[1210,960],[1205,870],[1130,815],[1060,870],[930,892],[820,855]];blob(g,sc,'#d2622a',8);g.save();g.beginPath();smooth(g,sc,true);g.clip();ink(g,[[700,940],[860,1055],[1060,1055],[1220,940]],90,'#93361f');ink(g,[[1100,850],[1165,870],[1190,925]],15,'#ffc183');for(const p of[[[735,850],[850,945],[1010,960],[1150,890]],[[760,905],[880,1000],[1010,1010]],[[820,865],[930,925],[1070,905]],[[1010,960],[1100,975],[1180,930]]])ink(g,p,8,'#6e2318');g.restore();
 // oreille
 blob(g,[[768,505],[728,490],[708,530],[722,590],[752,632],[782,620]],skin,7);ink(g,[[760,530],[732,522],[735,570],[757,600]],6,'#7a3f31');blob(g,[[750,632],[764,650],[750,672],[736,650]],'#e0a33e',4);
 // visage
 const F=[[770,330],[758,470],[768,600],[800,700],[872,780],[962,829],[1010,826],[1062,776],[1112,690],[1133,612],[1126,548],[1141,470],[1136,380],[1060,270],[900,250]];blob(g,F,skin,8);g.save();g.beginPath();smooth(g,F,true);g.clip();
 blob(g,[[740,300],[750,640],[800,725],[900,800],[960,845],[1000,832],[925,775],[850,690],[822,600],[835,520],[800,420]],shd);blob(g,[[750,250],[790,470],[850,440],[905,480],[960,430],[1030,470],[1085,425],[1160,460],[1160,220]],shd);
 g.globalAlpha=.3;g.fillStyle='#d8503a';for(const q of[[890,650,58,24],[1092,645,34,20]]){g.beginPath();g.ellipse(...q,-.05,0,TAU);g.fill()}g.globalAlpha=1;ink(g,[[1136,440],[1122,548],[1130,612],[1108,692],[1060,774]],15,'#ffe0b0');g.restore();
 for(const x of[862,884,906])ink(g,[[x+8,640],[x-4,658]],4,'#a34a3c');
 // suie
 g.globalAlpha=.34;blob(g,[[1040,655],[1092,682],[1076,702],[1026,674]],'#4b3336');g.globalAlpha=1;
 eye(g,912,554,142,90,o,.44-wide*.14,false);eye(g,1078,554,92,87,o,.44-wide*.14,true);
 const bw=-o*15+(FB.br||0)*-4,dn=FB.det||0;ink(g,[[828,474+bw+o*16-dn*16],[888,452+bw+o*4+dn*4],[974,472+bw-o*12+dn*34]],23,INK,.25);ink(g,[[1036,470+bw-o*12+dn*34],[1085,452+bw+o*3+dn*4],[1124,468+bw+o*15-dn*14]],19,INK,.25);
 ink(g,[[1030,600],[1048,646],[1024,655]],6.5,'#7a3f31');blob(g,[[1012,654],[1032,662],[1018,667]],'#8a4638');
 {const m=FB.m||0;if(m<.1)ink(g,[[970,728],[1006,731],[1040,725]],8,'#4a1f20');else{const w=30+m*8,h=8+m*30;blob(g,[[1007-w,728],[1007,722],[1007+w,726],[1007+w*.72,728+h*.72],[1007,728+h],[1007-w*.72,728+h*.72]],'#57201f',5);ink(g,[[1007-w*.6,729],[1007,726],[1007+w*.6,729]],6,'#fff0e0');if(m>.5)blob(g,[[995,722+h],[1007,715+h],[1019,722+h],[1007,727+h]],'#c8645a')}}ink(g,[[992,765],[1008,768],[1022,763]],5,'#a8604f');
 // mèches
 const hair='#221c24',lk=(p,s)=>{blob(g,p,hair,0);ink(g,p.concat([p[0]]),5,INK,.5)};
 blob(g,[[745,520],[715,400],[745,270],[850,175],[985,155],[1100,205],[1160,310],[1166,440],[1140,400],[1090,330],[960,320],[830,350],[790,430]],hair,6);
 [[[760,330],[735,470],[742+wv(1,7),610],[772+wv(1,9),690],[792,560],[812,440],[850,330]],[[820,290],[800,410],[822+wv(2,6),520],[880,420],[930,300]],[[900,270],[890,390],[926+wv(2.6,7),505],[975,400],[1010,280]],[[990,270],[995,380],[1040+wv(3,7),478],[1070,370],[1080,270]],[[1060,250],[1082,350],[1120+wv(3.4,6),452],[1150+wv(3.6,8),560],[1168,430],[1150,300]]].forEach(p=>blob(g,p,hair,0));
 [[[750,330],[733,470],[744+wv(1,7),610],[772+wv(1,9),690]],[[772+wv(1,9),690],[794,560],[812,450]],[[812,430],[822+wv(2,6),520],[880,420]],[[890,400],[926+wv(2.6,7),505],[975,400]],[[1000,390],[1040+wv(3,7),478],[1070,370]],[[1082,360],[1120+wv(3.4,6),452],[1150+wv(3.6,8),560],[1168,430]]].forEach(p=>ink(g,p,5));
 for(const p of[[[790,300],[850,235],[930,215]],[[960,212],[1040,225],[1090,275]],[[815,330],[865,275],[920,260]],[[985,255],[1040,270],[1075,310]]])ink(g,p,17,'#5d5068');ink(g,[[1000,160],[1105,208],[1160,310],[1168,420]],12,'#ffcf8e');ink(g,[[900,290],[905,360],[922,430]],5,'#4a3f54');ink(g,[[790,360],[775,470],[768,600]],6,'#4a3f54');
 g.restore();
 // onde perçue
 if(0)for(let k=0;k<3;k++){const q=(t-1.05-k*.16)/1.0;if(q>0&&q<1){g.globalAlpha=(1-q)*.6;g.strokeStyle='#fff1cf';g.lineWidth=9*(1-q)+1;g.beginPath();g.ellipse(960,1180,300+q*1500,90+q*620,0,0,TAU);g.stroke();g.globalAlpha=1}}
 const R=rng(21);for(let k=0;k<55;k++){const s=.4+R()*1.6,x=W+200-((R()*2300+t*420*s)%2300),y=R()*H+Math.sin(t*3+k)*16;g.globalAlpha=.25+R()*.5;g.fillStyle=k%3?'#ffdfa4':'#6b4c4a';g.beginPath();g.ellipse(x,y,2.5+s*3.5,1.5+s*1.6,.3,0,TAU);g.fill()}g.globalAlpha=1;g.restore()}
/* ---------- PLAN 3 ---------- */
let BGC,LEDGE,ROCKS=[];const HIT=1.5;
function buildC(){BGC=mk(2300,1400);let g=BGC.getContext('2d');g.save();g.translate(190,160);sky(g,'#5d7c90','#efbd8c','#ffdfae');glow(g,620,560,780,'#fff0be',1);cloud(g,300,250,430,'#ffe8cc',.4,2);cloud(g,1000,170,380,'#f6dccb',.32,6);g.restore();
 rock(g,[[0,560],[150,480],[260,600],[420,560],[560,800],[700,880],[760,1400],[0,1400]],'#c29783','#a98a90',11,110,.8);{const R=rng(77);for(let k=0;k<12;k++)house(g,40+k*46,720+R()*170,38+R()*18,50+R()*40,R,.5,-1)}rock(g,[[1180,700],[1310,520],[1420,640],[1600,420],[2300,300],[2300,1400],[1080,1400]],'#b98b7a','#9a7c86',12,110,.9);
 rock(g,[[1560,0],[1500,190],[1570,330],[1470,520],[1530,700],[1420,900],[1400,1160],[2300,1160],[2300,0]],'#805a52','#40313f',13,260,1.5);ink(g,[[1560,-20],[1500,190],[1570,330],[1470,520],[1530,700],[1420,900],[1400,1100]],11);
 LEDGE=mk(2300,700);g=LEDGE.getContext('2d');rock(g,[[0,64],[500,48],[1100,58],[1700,40],[2300,62],[2300,700],[0,700]],'#8f6a58','#251b26',14,300,1.1);blob(g,[[0,66],[500,50],[1100,60],[1700,42],[2300,64],[2300,92],[1600,76],[1000,100],[400,84],[0,104]],'#dca878',0);ink(g,[[0,64],[500,48],[1100,58],[1700,40],[2300,62]],10,INK,.6);
 const R=rng(99);for(let i=0;i<36;i++){const s=i<7?70+R()*65:14+R()*44,n=7+(R()*3|0),p=[];for(let k=0;k<n;k++){const a=k/n*TAU,r=s*(.72+R()*.36);p.push([Math.cos(a)*r,Math.sin(a)*r*.85])}ROCKS.push({s,p,x:980+R()*960-(i<7?-80:0),y:-120-R()*1250,v:420+R()*260,r:R()*6,w:(R()-.5)*4,sd:i,dx:(R()-.5)*60})}}
const PS={ // hanche, buste, tête, pied arrière, pied avant, prise, angle du maillet
 a:[-10,-262, 22,-420, 52,-512, -112,0, 108,0, 62,-262, 2.55],b:[-52,-236,-62,-400,-36,-496,-130,0, 96,0,-128,-420,3.5],c:[-34,-292,-66,-456,-34,-552,-128,0, 92,0,-112,-618,3.95],d:[62,-196,160,-312,212,-392,-136,0, 158,0, 286,-196,.66],e:[52,-206,146,-326,200,-412,-136,0, 158,0, 280,-200,.64]};
const lp=(p,q,t)=>p.map((v,i)=>L(v,q[i],t));
function pose(t){const h=HIT;if(t<.45)return lp(PS.a,PS.b,sm(t/.45));if(t<.95)return lp(PS.b,PS.c,1-Math.pow(1-seg(t,.45,.95),3));if(t<h-.12)return lp(PS.c,[-44,-286,-82,-450,-50,-546,-128,0,92,0,-130,-610,3.82],seg(t,.95,h-.12));if(t<h){return lp(PS.c,PS.d,Math.pow(seg(t,h-.16,h),1.6))}return lp(PS.d,PS.e,1-Math.exp(-(t-h)*3))}
function ik(a,b,l1,l2,s){const dx=b[0]-a[0],dy=b[1]-a[1],d=Math.min(Math.hypot(dx,dy),l1+l2-1),A=Math.atan2(dy,dx),c=Math.acos(cl((l1*l1+d*d-l2*l2)/(2*l1*d),-1,1));return[a[0]+Math.cos(A+s*c)*l1,a[1]+Math.sin(A+s*c)*l1]}
function limb(g,pts,ws,col,sh,rim){const shape=e=>{g.beginPath();for(let i=0;i<pts.length-1;i++){const a=pts[i],b=pts[i+1],A=Math.atan2(b[1]-a[1],b[0]-a[0]),r=ws[i]/2+e,s=ws[i+1]/2+e,m=[(a[0]+b[0])/2,(a[1]+b[1])/2],bu=(r+s)/2*1.1,nx=-Math.sin(A),ny=Math.cos(A);g.moveTo(a[0]+nx*r,a[1]+ny*r);g.arc(a[0],a[1],r,A+Math.PI/2,A+Math.PI*1.5);g.quadraticCurveTo(m[0]-nx*bu,m[1]-ny*bu,b[0]-nx*s,b[1]-ny*s);g.arc(b[0],b[1],s,A-Math.PI/2,A+Math.PI/2);g.quadraticCurveTo(m[0]+nx*bu,m[1]+ny*bu,a[0]+nx*r,a[1]+ny*r)}};shape(4);g.fillStyle=INK;g.fill();shape(0);g.fillStyle=col;g.fill();g.save();shape(0);g.clip();g.lineJoin=g.lineCap='round';const ln=(dx,dy,w,c)=>{g.strokeStyle=c;g.lineWidth=w;g.beginPath();pts.forEach((p,i)=>g.lineTo(p[0]+dx,p[1]+dy));g.stroke()};const w=Math.max(...ws);ln(w*.42,w*.3,w*.55,sh);if(rim)ln(-w*.47,-w*.2,w*.16,rim);g.restore()}
function hero(g,t,T){const p=pose(T),hip=[p[0],p[1]],ch=[p[2],p[3]],hd=[p[4],p[5]],fb=[p[6],p[7]-14],ff=[p[8],p[9]-14],gr=[p[10],p[11]],an=p[12],wind=T>HIT?2.2:1,sk='#d99a72',ss='#9d5849',rim='#ffe0a6',cl1='#433d49',cs='#242029';
 const ca=Math.cos(an),sa=Math.sin(an),at=k=>[gr[0]+ca*k,gr[1]+sa*k],g1=at(-34),g2=at(38),b=Math.atan2(ch[1]-hip[1],ch[0]-hip[0]),pr=[-Math.sin(b),Math.cos(b)],sh1=[ch[0]+pr[0]*30,ch[1]+18+pr[1]*30],sh2=[ch[0]-pr[0]*30,ch[1]+18-pr[1]*30];
 // écharpe
 for(const[k,w,c]of[[1.2,26,'#a8431f'],[0,34,'#d2622a']]){const a=[],e=[];for(let i=0;i<=7;i++){const u=i/7,x=ch[0]-10-u*(235+wind*22),y=ch[1]-12+u*(40-wind*40)+Math.sin(u*6-T*11+k)*u*36;a.push([x,y-w/2*(1-u*.2)]);e.unshift([x,y+w/2*(1+u*.2)])}blob(g,a.concat(e),c,5);ink(g,a.map((q,i)=>[q[0],q[1]+6]),6,'#ffb36a');ink(g,e.map(q=>[q[0],q[1]-6]),10,'#8a321d')}
 const arm=(s,h)=>{const e=ik(s,h,98,96,T<HIT-.06?-1:1);limb(g,[s,e],[42,33],sk,ss,rim);limb(g,[e,h],[33,25],sk,ss,rim);limb(g,[[L(e[0],h[0],.35),L(e[1],h[1],.35)],[L(e[0],h[0],.82),L(e[1],h[1],.82)]],[35,31],'#7a4a33','#4b2c28','#d89a5a');g.beginPath();g.arc(h[0],h[1],17,0,TAU);g.fillStyle=sk;g.fill();g.lineWidth=4;g.strokeStyle=INK;g.stroke()};
 const leg=(h,f,d)=>{const k=ik(h,[f[0],f[1]-14],142,140,-1);limb(g,[h,k],[68,50],d?'#38333e':cl1,cs,d?0:'#d99a62');limb(g,[k,[L(k[0],f[0],.72),L(k[1],f[1]-14,.72)]],[50,42],d?'#38333e':cl1,cs,d?0:'#d99a62');limb(g,[[L(k[0],f[0],.7),L(k[1],f[1]-14,.7)],[f[0],f[1]-12]],[28,24],sk,ss,0);blob(g,[[f[0]-20,f[1]-22],[f[0]-22,f[1]+10],[f[0]+18,f[1]+13],[f[0]+56,f[1]+12],[f[0]+52,f[1]],[f[0]+14,f[1]-20]],sk,4.5);ink(g,[[f[0]-16,f[1]+6],[f[0]+18,f[1]+9],[f[0]+50,f[1]+8]],7,ss);for(let i=0;i<3;i++)ink(g,[[f[0]+34+i*6,f[1]+2],[f[0]+38+i*6,f[1]+9]],3)};
 leg([hip[0]+14,hip[1]],ff,true);arm(sh2,g2);leg([hip[0]-12,hip[1]],fb,false);
 // torse
 const n=[-pr[0],-pr[1]],P=(c,k,o=0)=>[c[0]+n[0]*k,c[1]+n[1]*k+o],to=[P(ch,54,8),P(ch,20,-12),P(ch,-26,-10),P(ch,-56,12),P([L(ch[0],hip[0],.55),L(ch[1],hip[1],.55)],-43),P(hip,-44,10),P(hip,44,10),P([L(ch[0],hip[0],.55),L(ch[1],hip[1],.55)],40)];blob(g,to,'#57505c',6);g.save();g.beginPath();smooth(g,to,true);g.clip();const md=[L(ch[0],hip[0],.5),L(ch[1],hip[1],.5)];ink(g,[P(ch,-58,0),P(md,-40),P(hip,-44,10)],60,'#2d2833',.6);ink(g,[P(ch,57,4),P(md,43),P(hip,46)],15,rim,.4);ink(g,[P(ch,-8,26),P(md,-12),P(hip,-10,-20)],5);ink(g,[P(hip,-48,-14),P(hip,0,-6),P(hip,48,-14)],26,'#8f5a34',.9);g.fillStyle='#e8b657';g.beginPath();g.arc(...P(hip,8,-6),11,0,TAU);g.fill();g.restore();
 // tête
 limb(g,[[ch[0]+2,ch[1]-2],[hd[0]-4,hd[1]+20]],[30,28],sk,ss,0);const R=T>HIT?.28:T>.45?-.2:0;g.save();g.translate(hd[0],hd[1]);g.rotate(R);const w=k=>Math.sin(T*13-k)*5*wind;
 blob(g,[[-30,-44],[-52-w(1),-10],[-66-w(2)*1.5,26],[-36,22],[-30,38],[0,20]],'#1d181f',4);const fc=[[-28,-32],[-26,16],[-6,41],[17,49],[34,35],[42,14],[46,4],[41,-6],[43,-32],[10,-50]];blob(g,fc,sk,5);g.save();g.beginPath();smooth(g,fc,true);g.clip();blob(g,[[-34,-40],[-30,20],[0,52],[18,54],[-4,26],[-8,-4],[46,-14],[50,-46]],ss);g.restore();blob(g,[[-22,-6],[-34,-8],[-34,12],[-20,18]],sk,4);
 g.fillStyle='#fff6e6';poly(g,[[13,-9],[33,-7],[32,7],[17,7]]);g.fill();g.fillStyle='#8a3d17';g.beginPath();g.ellipse(26,0,5,8,0,0,TAU);g.fill();g.fillStyle='#180b0d';g.beginPath();g.ellipse(27,0,2.5,4.5,0,0,TAU);g.fill();ink(g,[[9,-7],[22,-12],[36,-7]],7,INK,.5);ink(g,[[8,-24],[22,-20],[39,-12]],8,INK,.4);if(T>HIT-.14&&T<HIT+1.1){blob(g,[[20,20],[36,18],[35,30],[24,32]],'#57201f',3.5);ink(g,[[22,21],[35,20]],4,'#fff')}else ink(g,[[19,26],[28,24],[36,25]],5,'#4a1f20');
 blob(g,[[-38,2],[-46,-30],[-26,-60],[10,-68],[42,-54],[52,-26],[46+w(1)*.5,-4],[36,-24],[26,-10],[16,-28],[4,-6],[-8,-26],[-18,4],[-24,24+w(2)]],'#221c24',4.5);ink(g,[[-36,-26],[-20,-52],[8,-61]],8,'#ffcf8e');ink(g,[[2,-50],[22,-47],[36,-36]],7,'#5d5068');g.restore();
 blob(g,[[ch[0]-46,ch[1]-8],[ch[0]-14,ch[1]-28],[ch[0]+34,ch[1]-22],[ch[0]+48,ch[1]],[ch[0]+20,ch[1]+22],[ch[0]-26,ch[1]+18]],'#d2622a',5);ink(g,[[ch[0]-36,ch[1]+6],[ch[0],ch[1]+15],[ch[0]+42,ch[1]+2]],11,'#8a321d');ink(g,[[ch[0]-34,ch[1]-8],[ch[0]-8,ch[1]-18],[ch[0]+20,ch[1]-16]],6,'#ffb36a');
 // maillet
 limb(g,[at(-62),at(186)],[15,15],'#8a5a35','#4b2c28','#f0bd7c');g.save();g.translate(...at(200));g.rotate(an);const q=g.createLinearGradient(-38,0,38,0);q.addColorStop(0,'#ffdf9a');q.addColorStop(.35,'#c98b3c');q.addColorStop(1,'#5b3a2b');g.fillStyle=q;g.strokeStyle=INK;g.lineWidth=6;g.beginPath();g.roundRect(-38,-74,76,148,9);g.fill();g.stroke();g.fillStyle='#5f3b27';g.fillRect(-36,-52,72,9);g.fillRect(-36,43,72,9);g.strokeStyle='#5f3b27';g.lineWidth=4;for(const r of[9,19]){g.beginPath();g.arc(0,0,r,0,TAU);g.stroke()}g.restore();
 arm(sh1,g1);return at(200)}
function drawRock(g,r,x,y,a){g.save();g.translate(x,y);g.rotate(a);blob(g,r.p,'#96705f',r.s>50?7:4.5,true);g.save();poly(g,r.p);g.clip();const p=r.p,n=p.length,c=[r.s*.3*Math.cos(r.sd*2.1),r.s*.3*Math.sin(r.sd*2.1)];for(let i=0;i<n;i++){const A=p[i],B=p[(i+1)%n],m=Math.atan2((A[1]+B[1])/2,(A[0]+B[0])/2)+a,l=Math.cos(m+2.4);poly(g,[c,A,B]);g.fillStyle=l>0?'#ffdba6':'#2b1d2c';g.globalAlpha=Math.abs(l)*.55;g.fill()}g.globalAlpha=.7;for(const i of[r.sd%n,(r.sd+3)%n])ink(g,[p[i],c],r.s>50?6:3.5,INK,.25);g.restore();g.restore()}
const GY=850,HX=640,SC=1.08,IX=HX+445*SC;
function planC(g,t){const T=Math.floor(t*(Math.abs(t-HIT)<.2?24:12)+1e-4)/(Math.abs(t-HIT)<.2?24:12),d=t-HIT,after=d>=0,sh=after?Math.exp(-d*3.4)*26:3,z=after?L(1.2,1.03,1-Math.exp(-d*2.2)):L(1.0,1.16,sm(t/1.4));
 const N=W/2;g.save();g.translate(N+Math.sin(t*83)*sh,H/2+Math.cos(t*97)*sh);g.scale(z,z);const fx=after?L(900,1000,sm(d/2.5)):L(930,800,sm(t/1.3));g.translate(-fx,-H/2+(after?100*Math.exp(-d*9):105*sm(t/.8)));
 const par=(fx-930)*.3;g.drawImage(BGC,-190+par,-160);
 // fissures lumineuses de la paroi
 if(after){const R=rng(31);for(let k=0;k<7;k++){let x=1330+R()*560,y=870;const P=[[x,y]];for(let i=0;i<8;i++)P.push([x+=(R()-.5)*90,y-=50+R()*65]);const n=Math.max(2,Math.ceil(cl((d-.1)*2.6)*9));ink(g,P.slice(0,n),11);ink(g,P.slice(0,n),4.5,'#ffe2a0')}}
 // temps des pierres : gel puis lente remontée
 const pos=r=>{let tt=Math.min(t,HIT),y=r.y+r.v*(tt+.55)+130*(tt+.55)**2,x=r.x+r.dx*tt,a=r.r+r.w*tt;if(after){const e=1-Math.exp(-d*5);y+=e*r.v*.1-sm(d/2)*r.s*.9+Math.sin(d*2+r.sd)*5;a+=r.w*(.12*e+.05*d)}return[x,y,a]};
 ROCKS.forEach(r=>{if(r.s<50){const q=pos(r);if(q[1]<GY+10){if(!after){g.globalAlpha=.3;for(const o of[-.5,0,.45])ink(g,[[q[0]+o*r.s,q[1]-r.v*(.3+.12*o)],[q[0]+o*r.s,q[1]-r.s*.7]],4,'#fff0d4');g.globalAlpha=1}drawRock(g,r,...q)}}});
 g.drawImage(LEDGE,-190,GY-62);
 // ombre au sol
 g.globalAlpha=.42;g.fillStyle='#1d1320';g.beginPath();g.ellipse(HX+40,GY+8,230,17,0,0,TAU);g.fill();g.globalAlpha=1;
 if(after){const R=rng(8);for(let k=0;k<11;k++){const a=k/11*TAU+R()*.3,P=[[IX,GY+14]];let r=0;for(let i=0;i<5;i++){r+=35+R()*52;P.push([IX+Math.cos(a+(R()-.5)*.4)*r*1.5,GY+14+Math.max(-10,Math.sin(a+(R()-.5)*.3)*r*.35)])}ink(g,P,15,INK,.3)}}
 g.save();g.translate(HX,GY);g.scale(SC,SC);
 if(d>-.12&&d<.05){const o=[],q=[];for(let i=0;i<=14;i++){const T2=Math.max(HIT-.15,T-.1)+(T-Math.max(HIT-.15,T-.1))*i/14,p=pose(T2),c=Math.cos(p[12]),n=Math.sin(p[12]),w=i/14;o.push([p[10]+c*240,p[11]+n*240]);q.unshift([p[10]+c*(240-95*w),p[11]+n*(240-95*w)])}if(T>HIT-.14){g.globalAlpha=.8;blob(g,o.concat(q),'#ffdf9a',0);ink(g,o,12,'#fff');ink(g,q,8,'#a8632e');g.globalAlpha=1}}
 hero(g,t,T);g.restore();
 if(after){ // onde au sol et dans l'air
  const TT=Math.floor(d*24)/24;for(let k=0;k<3;k++){const q=d-k*.2;if(q<=0)continue;const r=1250*(1-Math.exp(-q*2)),al=Math.exp(-q*1.05);const ring=(sy,cy,lw)=>{const P=[];for(let a=0;a<TAU;a+=TAU/64)P.push([IX+Math.cos(a)*(r+Math.sin(a*5+k*2+TT*6)*r*.007),cy+Math.sin(a)*(r*sy+Math.sin(a*4+k+TT*5)*r*.004)]);g.lineJoin='round';g.beginPath();smooth(g,P,true);g.strokeStyle=INK;g.globalAlpha=al*.8;g.lineWidth=lw+7;g.stroke();g.strokeStyle='#fff3cf';g.globalAlpha=al;g.lineWidth=lw;g.stroke();g.globalAlpha=1};ring(.13,GY+14,11*al+2);if(k<1)ring(.8,GY-30,9*al+2)}
  const R=rng(55);for(let k=0;k<46;k++){const a=-Math.PI*(.06+.88*R()),v=260+R()*900,e=(1-Math.exp(-d*3.2))/3.2,x=IX+Math.cos(a)*v*e*1.3,y=GY+Math.sin(a)*v*e+25*d*d,s=4+R()*13;poly(g,[[x-s,y],[x-s*.2,y-s],[x+s,y-s*.2],[x+s*.3,y+s*.8]]);g.fillStyle=k%3?'#6f4e46':'#f2c48d';g.fill();g.strokeStyle=INK;g.lineWidth=2.5;g.stroke()}
  const D=[];for(let k=0;k<34;k++){const s=k%2?1:-1,q=1-Math.exp(-d*(1.3+R())),u=R(),f=cl(1-d/3.1);D.push([IX+s*q*(90+u*720),GY+12-q*R()*70*(1.2-u),(20+R()*50)*(.35+q)*(1.15-u*.6)*f])}
  for(const[dx,dy,e,c]of[[0,0,4,INK],[0,0,0,'#a87c69'],[-.14,-.16,-.2,'#dcb48c'],[-.26,-.3,-.45,'#f7dcb4']]){g.fillStyle=c;for(const[x,y,r]of D){const rr=e>0?r+e:r*(1+e);if(r<13+d*16)continue;g.beginPath();g.ellipse(x+dx*r,y+dy*r*.7,rr*1.15,rr*.68,0,0,TAU);g.fill()}}
  if(d<.5)glow(g,IX,GY,700,'#fff2c4',(1-d*2)*.95)}
 ROCKS.forEach(r=>{if(r.s>=50){const q=pos(r);if(q[1]<GY-20)drawRock(g,r,...q)}});
 g.restore();
 // drainage de la couleur par l'onde
 if(after&&d<HOLD+1.3){const c=planC.tmp||(planC.tmp=mk()),h=c.getContext('2d');h.filter='grayscale(1) contrast(1.55) brightness(1.3) sepia(.22)';h.drawImage(cv,0,0);h.filter='none';g.save();const cx=N+(IX-fx)*z,cy=H/2+(GY-H/2+100*Math.exp(-d*9))*z,r=2100*(1-Math.exp(-d*2.6)),r2=d>HOLD?2300*Math.pow((d-HOLD)/1.05,1.6):0;g.beginPath();g.arc(cx,cy,r,0,TAU);if(r2)g.arc(cx,cy,r2,0,TAU,true);g.clip('evenodd');g.drawImage(c,0,0);g.restore()}
 // lignes de vitesse
 if(d>-.55&&d<.25){const R=rng(1000+Math.floor(t*12));g.save();g.globalAlpha=d<0?.55:.8;for(let k=0;k<70;k++){const a=R()*TAU,r=720+R()*260,w=.004+R()*.012;poly(g,[[W/2+Math.cos(a)*r*1.15,H/2+Math.sin(a)*r*.72],[W/2+Math.cos(a-w)*1700,H/2+Math.sin(a-w)*1700],[W/2+Math.cos(a+w)*1700,H/2+Math.sin(a+w)*1700]]);g.fillStyle=d<0?INK:'#fff4d6';g.fill()}g.restore()}
 // image d'impact
 const fi=Math.round(d*24);if(fi===0||fi===1){const c=mk(),h=c.getContext('2d');h.filter='grayscale(1) contrast(5)'+(fi?'':' invert(1)');h.drawImage(cv,0,0);g.drawImage(c,0,0)}}
/* ---------- finition ---------- */
const GR=mk(512,512);{const h=GR.getContext('2d'),I=h.createImageData(512,512),R=rng(1);for(let i=0;i<I.data.length;i+=4){const v=128+(R()-.5)*95;I.data[i]=I.data[i+1]=I.data[i+2]=v;I.data[i+3]=255}h.putImageData(I,0,0)}
const BL=mk(480,270),bl=BL.getContext('2d');
function finish(f){bl.filter='brightness(.72) contrast(1.9) blur(7px)';bl.drawImage(cv,0,0,480,270);G.save();G.globalCompositeOperation='screen';G.globalAlpha=.3;G.imageSmoothingQuality='high';G.drawImage(BL,0,0,W,H);G.restore();const q=G.createRadialGradient(W/2,H/2,520,W/2,H/2,1180);q.addColorStop(0,'#1a102000');q.addColorStop(1,'#1a1020a0');G.fillStyle=q;G.fillRect(0,0,W,H);G.save();G.globalCompositeOperation='overlay';G.globalAlpha=.2;const R=rng(f>>1);const ox=R()*512|0,oy=R()*512|0;for(let x=-ox;x<W;x+=512)for(let y=-oy;y<H;y+=512)G.drawImage(GR,x,y);G.restore()}

