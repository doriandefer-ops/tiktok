"""Reprend le moteur du test d'image (../test10s/scene.html) et le rend paramétrable -> base.js"""
from pathlib import Path
d=Path(__file__).parent; s=(d/'../test10s/scene.html').read_text().split('<script>')[1].split('</script>')[0]
def r(a,b,n=1):
    global s
    assert s.count(a)==n,(s.count(a),a); s=s.replace(a,b)
r("const u=sm(t/3.6)*.75+t/3.6*.25,cam","const u=AU,cam")
r("g.globalAlpha=(1-q)*.6*cl(q*8);","g.globalAlpha=(1-q)*.6*cl(q*8)*BELL;")
r("o=t<1.05?.0:cl((T-1.0)/.14),br=Math.sin(t*2.2)*4,wide=t>1.05?Math.exp(-(t-1.1)*1.5):0","o=FB.o,br=Math.sin(t*2.2)*4,wide=FB.wide||0")
r("sh=t>1.05?Math.exp(-(t-1.05)*5)*9:0","sh=FB.sh||0"); r("z=L(1.0,1.1,sm(t/2.3))","z=FB.z||1")
r("if(t>1.05)for(let k=0;k<3;k++)","if(0)for(let k=0;k<3;k++)")
r("const bw=-o*15;","const bw=-o*15+(FB.br||0)*-4,dn=FB.det||0;")
r("[828,474+bw+o*16],[888,452+bw+o*4],[974,472+bw-o*12]","[828,474+bw+o*16-dn*16],[888,452+bw+o*4+dn*4],[974,472+bw-o*12+dn*34]")
r("[1036,470+bw-o*12],[1085,452+bw+o*3],[1124,468+bw+o*15]","[1036,470+bw-o*12+dn*34],[1085,452+bw+o*3+dn*4],[1124,468+bw+o*15-dn*14]")
a=s.index("if(o<.5)ink(g,[[968,727]"); b=s.index("ink(g,[[992,765]")
s=s[:a]+"{const m=FB.m||0;if(m<.1)ink(g,[[970,728],[1006,731],[1040,725]],8,'#4a1f20');else{const w=30+m*8,h=8+m*30;blob(g,[[1007-w,728],[1007,722],[1007+w,726],[1007+w*.72,728+h*.72],[1007,728+h],[1007-w*.72,728+h*.72]],'#57201f',5);ink(g,[[1007-w*.6,729],[1007,726],[1007+w*.6,729]],6,'#fff0e0');if(m>.5)blob(g,[[995,722+h],[1007,715+h],[1019,722+h],[1007,727+h]],'#c8645a')}}"+s[b:]
r("const ix=cx+(far?3:7),iy=cy-h*.07","const ix=cx+(far?3:7)+GZ[0],iy=cy-h*.07+GZ[1]")
r("q.addColorStop(0,'#4a2013');q.addColorStop(.5,'#b25a1e');q.addColorStop(1,'#ffc25a')","q.addColorStop(0,IR[0]);q.addColorStop(.5,IR[1]);q.addColorStop(1,IR[2])")
r("r2=d>1.15?2300*Math.pow((d-1.15)/1.05,1.6):0","r2=d>HOLD?2300*Math.pow((d-HOLD)/1.05,1.6):0"); r("if(after&&d<2.5)","if(after&&d<HOLD+1.3)")
a=s.index(" for(const p of[[[760,262],[712"); b=s.index(" for(const p of[[[790,300],[850,235]"); s=s[:a]+s[b:]
r("ink(g,[[out[0]-d*16,out[1]-4]","if(LASH)ink(g,[[out[0]-d*16,out[1]-4]")
r("g.beginPath();g.arc(x+dx*r,y+dy*r,rr,0,TAU);g.fill()}}","g.beginPath();g.ellipse(x+dx*r,y+dy*r*.7,rr*1.15,rr*.68,0,0,TAU);g.fill()}}")
r("buildA();buildB();buildC();","")
s=s[:s.index("window.render=")]
(d/'base.js').write_text("let AU=0,BELL=1,FB={o:1},GZ=[0,0],IR=['#4a2013','#b25a1e','#ffc25a'],HOLD=1.15,LASH=1;\n"+s)
