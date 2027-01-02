"""Mixage original de la séquence (90 s). python3 son.py <dossier voix> sortie.wav"""
import sys,json,wave,numpy as np
from pathlib import Path
SR=48000;N=SR*90;t=np.arange(N)/SR;rg=np.random.default_rng(7);V=Path(sys.argv[1]);HIT=68.0
def bruit(a,b):
    X=np.fft.rfft(rg.standard_normal(N));f=np.fft.rfftfreq(N,1/SR);x=np.fft.irfft(X/(1+(a/np.maximum(f,1))**4)/(1+(f/b)**4),N);return x/np.abs(x).max()
env=lambda*p:np.interp(t,[a for a,_ in p],[b for _,b in p])
m=np.zeros(N)
def pose(x,t0,g=1):
    i=int(t0*SR);n=min(len(x),N-i);m[i:i+n]+=g*x[:n]
U=lambda d:np.arange(int(d*SR))/SR
def cloche(f,d,L=7):
    u=U(L);return np.minimum(u*300,1)*sum(a*np.sin(2*np.pi*f*r*u+i)*np.exp(-u*(1+i*.6)/d) for i,(r,a) in enumerate([(.5,.6),(1,1),(1.19,.5),(1.5,.35),(2,.5),(2.74,.25),(4.1,.12)]))*np.minimum((L-u)*2,1)
def choc(f=52,d=.35):
    u=U(d*7);return np.sin(2*np.pi*(f*u+5*(1-np.exp(-u*22))))*np.exp(-u/d)
def bloc(d=.05,lo=.5):
    u=U(d*8);x=rg.standard_normal(len(u));x=np.convolve(x,np.ones(int(2/lo))/int(2/lo),'same');return x*np.exp(-u/d)
def nappe(fs,t0,t1,g,att=1.5):
    global m
    e=np.interp(t,[t0,t0+att,t1-att,t1],[0,1,1,0])
    for k,f in enumerate(fs):
        for dt in(-.4,.35): 
            p=2*np.pi*(f+dt)*t+.9*np.sin(2*np.pi*4.7*t+k); m+=g*e*(np.sin(p)+.4*np.sin(2*p)+.2*np.sin(3*p))/len(fs)
# vent, rumeur, grondements
m+=.13*bruit(180,900)*env((0,.4),(30,.5),(34,1),(41,1),(47,.6),(66,.6),(67.8,0),(74,0),(74.1,.7),(78.8,.6),(79.2,.12),(86,0))*(1+.35*np.sin(.9*t))
m+=.55*bruit(30,240)*env((0,0),(45,0),(47.4,.35),(49,1),(52,.6),(60,.6),(65,.8),(67.8,0),(74,0),(74.05,1.1),(78,.4),(79.2,.1),(82,0))
m+=.3*bruit(300,2600)*env((0,0),(47.4,0),(48.8,.7),(50.5,.5),(53,.2),(66,.3),(67.8,0),(74,0),(74.05,1),(76.5,.25),(79,0))
# la cloche : frappes et bourdon, puis extinction
for a in(.3,3.3,6.3,9.3,12.3,15.3,18.3,21.3,24.3,27.3): pose(cloche(98,2.6),a,.17 if a<18 else .10)
b=env((0,.6),(13,.7),(19,.35),(29,.35),(31,.5),(33.4,0),(90,0)); m+=.07*b*(np.sin(2*np.pi*98*t)+.6*np.sin(2*np.pi*49*t)+.3*np.sin(2*np.pi*196.7*t))
# musique
nappe([146.8,220,293.7],.5,19,.045); nappe([130.8,196,311.1],19,31,.032); nappe([110,164.8,174.6],38,48,.05)
for i,ch in enumerate([[73.4,110,174.6],[69.3,103.8,164.8],[65.4,98,155.6],[73.4,116.5,174.6]]): nappe(ch,47.5+i*4.4,52.4+i*4.4,.085,.5)
mel=[293.7,349.2,329.6,293.7,440,415.3,392,349.2]
for i,f in enumerate(mel):
    u=U(1.1);pose(np.sin(2*np.pi*f*u+.8*np.sin(2*np.pi*5*u))*np.minimum(u*12,1)*np.exp(-u*1.6)+.4*np.sin(4*np.pi*f*u)*np.exp(-u*3),52+i*1.0,.085)
pas=.29
for i in range(int(13.2/pas)):
    a=52+i*pas; pose(choc(58 if i%4 else 46,.13),a,.34 if i%4==0 else .2); 
    if i%2: pose(bloc(.02),a,.05)
    if a<60: pose(bloc(.03,.3),a+.03,.16)   # pas sur les planches
for k in range(6): pose(choc(60,.16),65.1+k*.3,.3+.05*k)
# bruitages
for a in(13.8,15.1,16.4,17.7): 
    u=U(.35);pose(np.sin(2*np.pi*(900+500*np.sin(40*u))*u)*np.exp(-u*12),a,.045);pose(bloc(.02),a,.09)
for a in(48.0,48.5,49.2,49.9,50.6,51.3): pose(bloc(.12,.1),a,.4);pose(choc(42,.3),a,.35)
m[int(67.6*SR):int(67.98*SR)]+=.35*np.linspace(0,1,int(67.98*SR)-int(67.6*SR))*bruit(500,5000)[:int(67.98*SR)-int(67.6*SR)]
m*=env((0,0),(.6,1),(90,1))
# impact : un coup, puis le silence
pose(choc(38,.3),HIT,1.2);pose(bloc(.09,.2),HIT,.8);m[int(68.55*SR):int(73.95*SR)]*=0
pose(choc(34,.7),74.0,.9);pose(bloc(.3,.1),74.0,.6);pose(choc(55,.15),75.28,.6);pose(bloc(.05,.2),75.28,.35)
for a in(75.0,75.6,76.3,77.0): pose(bloc(.14,.1),a,.35)
# acouphène et son étouffé
m+=.035*np.sin(2*np.pi*3100*t)*env((0,0),(78.6,0),(79.4,1),(83,.7),(86,0),(90,0))
m+=.07*bruit(90,260)*env((0,0),(81.3,0),(81.6,1),(84.6,1),(85,0),(90,0))*np.abs(np.sin(8.5*t)*np.sin(2.5*t))  # Pim, inaudible
for k in range(7): pose(choc(44,.12),79.6+k*.9,.16);pose(choc(40,.12),79.82+k*.9,.1)
pose(cloche(73.4,2.8,3.8),86.2,.3)
# voix : la musique s'efface dessous
E=json.loads((Path(__file__).parent/'voix.js').read_text()[9:].rstrip().rstrip(';'));duck=np.ones(N);vo=np.zeros(N)
for k,(t0,_) in E.items():
    with wave.open(str(V/f"{k}.wav")) as w: x=np.frombuffer(w.readframes(w.getnframes()),'<i2')/32768
    i=int(t0*SR);vo[i:i+len(x)]+=.62*x
    if k=='por1': vo[i:i+len(x)]*=1.15
    duck=np.minimum(duck,np.interp(t,[t0-.25,t0,t0+len(x)/SR,t0+len(x)/SR+.4],[1,.42,.42,1]))
ec=sum(g*np.roll(vo,int(d*SR)) for d,g in((.061,.09),(.113,.06),(.19,.035)))
w=int(.012*SR);b=np.tanh(m*1.1)*duck
st=np.stack([b+vo+ec,.8*b+.2*np.roll(b,w)+vo+np.roll(ec,w)],1)*env((0,1),(89.4,1),(90,0))[:,None]
st=np.tanh(st*1.15);st*=.89/np.abs(st).max()
with wave.open(sys.argv[2],'wb') as f:f.setnchannels(2);f.setsampwidth(2);f.setframerate(SR);f.writeframes((st*32767).astype('<i2').tobytes())
