"""Bande-son originale de synthèse (10 s). Usage : python3 son.py sortie.wav"""
import sys, wave, numpy as np
SR=48000; N=SR*10; t=np.arange(N)/SR; rg=np.random.default_rng(4); HIT=5.75+1.5
def bruit(f0,f1,n=N):
    X=np.fft.rfft(rg.standard_normal(n)); f=np.fft.rfftfreq(n,1/SR)
    x=np.fft.irfft(X/(1+(f0/np.maximum(f,1))**4)/(1+(f/f1)**4),n); return x/np.abs(x).max()
def env(*p): return np.interp(t,[a for a,_ in p],[b for _,b in p])
def cloche(t0,f,d,g):
    u=np.maximum(t-t0,0); return g*(t>=t0)*np.minimum(u*300,1)*sum(a*np.sin(2*np.pi*f*r*u+i)*np.exp(-u*(1+i*.6)/d) for i,(r,a) in enumerate([(.5,.6),(1,1),(1.19,.5),(1.5,.35),(2,.5),(2.74,.25),(4.1,.12)]))
def choc(t0,g,f=52,d=.35):
    u=np.maximum(t-t0,0); return g*(t>=t0)*np.sin(2*np.pi*(f*u+5*(1-np.exp(-u*22))))*np.exp(-u/d)
m=.16*bruit(200,900)*env((0,.5),(3.4,.8),(5.7,1),(7.1,1),(7.25,0),(8.4,0),(8.5,.8),(10,.3))
m+=cloche(.25,98,3.2,.2)+cloche(2.0,98,2.6,.16)
for f in (98,146.8,196,233.1): m+=.035*np.sin(2*np.pi*f*t+.4*np.sin(5*t))*env((0,0),(1.5,1),(4.4,1),(4.6,.1),(5.7,0),(10,0))
m+=choc(4.55,.55,46,.5)                                  # elle perçoit l'onde
for k in range(7): m+=choc(5.75+k*.17,.28+.05*k,66,.14)   # tambours
m+=.3*bruit(60,420)*env((0,0),(5.6,0),(6,.8),(7.1,1),(7.22,0),(10,0))
m+=.34*bruit(500,5000)*env((0,0),(7.08,0),(7.2,1),(7.25,0),(10,0))  # sifflement du maillet
m*=env((0,0),(.3,1),(10,1))
m+=choc(HIT,1.1,40,.3)+.6*bruit(80,3500)*env((0,0),(HIT-.001,0),(HIT,1),(HIT+.12,.2),(HIT+.3,0),(10,0))
m+=.02*np.sin(2*np.pi*3100*t)*env((0,0),(7.4,0),(7.8,1),(8.4,1),(8.9,0),(10,0))  # acouphène dans le silence
m+=cloche(8.4,73.4,2.6,.34)+choc(8.4,.4,37,.6)
m=np.tanh(m*1.15)*env((0,1),(9.6,1),(10,0)); w=int(.011*SR)
st=np.stack([m,.85*m+.15*np.roll(m,w)],1); st=st/np.abs(st).max()*.89
with wave.open(sys.argv[1],'wb') as f: f.setnchannels(2); f.setsampwidth(2); f.setframerate(SR); f.writeframes((st*32767).astype('<i2').tobytes())
