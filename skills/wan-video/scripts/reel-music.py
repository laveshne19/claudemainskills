# Original backing track, synthesized from scratch (no samples), so it is free to use.
import numpy as np, wave, sys
sr=44100; bpm=100; beat=60/bpm; dur=float(sys.argv[1]); n=int(sr*dur); t=np.arange(n)/sr
out=np.zeros(n)
def env(length,a=0.01,r=0.3):
    e=np.ones(length); ai=int(a*sr); ri=min(int(r*sr),length-ai)
    e[:ai]=np.linspace(0,1,ai); e[-ri:]=np.linspace(1,0,ri)**2; return e
def add(sig,start):
    i=int(start*sr)
    if i>=n: return
    sig=sig[:n-i]; out[i:i+len(sig)]+=sig
note=lambda m:440*2**((m-69)/12)
chords=[[57,60,64,67],[53,57,60,64],[48,52,55,59],[55,59,62,65]]  # Am7 Fmaj7 Cmaj7 G7
bar=beat*4; rng=np.random.default_rng(3)
for b in range(int(dur/bar)+1):
    ch=chords[b%4]; L=int(bar*sr); tt=np.arange(L)/sr
    pad=sum(np.sin(2*np.pi*note(m)*tt)+0.35*np.sin(2*np.pi*note(m)*2*tt+0.4)+0.5*np.sin(2*np.pi*note(m)*1.004*tt) for m in ch)
    add(pad*env(L,0.25,0.6)*0.045,b*bar)
    bassf=note(ch[0]-24)
    for k,off in enumerate([0,1.5,2.5,3]):
        Lb=int(beat*0.9*sr); tb=np.arange(Lb)/sr
        add((np.sin(2*np.pi*bassf*tb)+0.3*np.sin(2*np.pi*bassf*2*tb))*env(Lb,0.005,0.25)*0.22,b*bar+off*beat)
    for k in range(8):   # plucked arpeggio
        m=ch[[0,2,1,3,2,3,1,2][k]]+12; Lp=int(beat*0.5*sr); tp=np.arange(Lp)/sr
        add(np.sin(2*np.pi*note(m)*tp)*np.exp(-tp*9)*0.11,b*bar+k*beat/2)
    if b>=1:             # drums come in after the first bar
        for k in range(4):
            Lk=int(0.28*sr); tk=np.arange(Lk)/sr
            add(np.sin(2*np.pi*(48+90*np.exp(-tk*28))*tk)*np.exp(-tk*11)*0.55,b*bar+k*beat)
        for k in (1,3):
            Ls=int(0.16*sr); ts=np.arange(Ls)/sr
            add(rng.standard_normal(Ls)*np.exp(-ts*32)*0.13+np.sin(2*np.pi*190*ts)*np.exp(-ts*30)*0.1,b*bar+k*beat)
        for k in range(8):
            Lh=int(0.05*sr); th=np.arange(Lh)/sr; h=rng.standard_normal(Lh); h=np.diff(h,prepend=0)
            add(h*np.exp(-th*90)*(0.05 if k%2 else 0.03),b*bar+k*beat/2)
out*=np.clip(t/0.4,0,1)*np.clip((dur-t)/1.5,0,1)
out=np.tanh(out*1.6); out/=np.abs(out).max()/0.85
st=np.stack([out,np.roll(out,int(0.012*sr))*0.96],1)
w=wave.open(sys.argv[2],'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr); w.writeframes((st*32767).astype('<i2').tobytes()); w.close()
