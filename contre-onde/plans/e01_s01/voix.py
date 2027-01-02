"""Voix de maquette (Piper, hors ligne). python voix.py <dossier modèles> <dossier sortie> ; écrit aussi voix.js et le .srt"""
import sys,json,wave,numpy as np
from pathlib import Path
from piper import PiperVoice,SynthesisConfig
M,O=map(Path,sys.argv[1:3]); O.mkdir(exist_ok=True,parents=True); D=Path(__file__).parent
# id, début (s), modèle, locuteur, débit, hauteur, nom, texte
R=[("pim1",19.5,"siwis",None,1.05,1.24,"Pim","Elle est juste."),("ysa1",22.0,"upmc",0,1.1,.97,"Ysaure","Elle est fatiguée."),
("pim2",24.3,"siwis",None,1.0,1.24,"Pim","Ça s'entend pas, la fatigue."),("ysa2",27.6,"upmc",0,1.15,.97,"Ysaure","Non. Ça se sent."),
("pim3",41.5,"siwis",None,1.1,1.24,"Pim","Ysaure... J'entends plus rien."),("ysa3",44.5,"upmc",0,.95,.97,"Ysaure","Remonte. Tout de suite."),
("por1",60.3,"tom",None,.85,.96,"Le porteur","Laisse ! Ça va tomber !"),("ysa4",63.0,"upmc",0,1.05,.97,"Ysaure","Je sais. Tiens-toi.")]
V={};E={};srt=[]
f=lambda s:"%02d:%02d:%02d,%03d"%(s//3600,s%3600//60,s%60,round(s%1*1000)%1000)
for i,(k,t0,m,sp,ls,p,nom,tx) in enumerate(R):
    v=V.setdefault(m,PiperVoice.load(str(M/f"{m}.onnx"))); a=np.concatenate([c.audio_float_array for c in v.synthesize(tx,SynthesisConfig(speaker_id=sp,length_scale=ls*p))]); sr=v.config.sample_rate
    n=int(len(a)/p*48000/sr); a=np.interp(np.arange(n)*sr*p/48000,np.arange(len(a)),a); a/=np.abs(a).max()
    act=np.where(np.abs(a)>.03)[0]; a=a[max(0,act[0]-800):act[-1]+2500]
    with wave.open(str(O/f"{k}.wav"),'wb') as w: w.setnchannels(1);w.setsampwidth(2);w.setframerate(48000);w.writeframes((a*30000).astype('<i2').tobytes())
    e=np.array([np.sqrt(np.mean(a[j:j+2000]**2)) for j in range(0,len(a),2000)]); E[k]=[t0,[round(float(x),2) for x in np.clip(e/np.percentile(e,92),0,1)]]
    d=len(a)/48000; print(k,round(t0,2),round(t0+d,2)); srt.append(f"{i+1}\n{f(t0)} --> {f(t0+d+.3)}\n{tx.replace('...','…')}\n")
(D/'voix.js').write_text("const VO="+json.dumps(E)+";\n"); (D/'../../voix/e01_s01.srt').write_text("\n".join(srt))
