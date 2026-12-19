import numpy as np, soundfile as sf, json
sr=44100; T=json.load(open("timing.json"))["total"]+1.2
t=np.arange(int(sr*T))/sr
chords=[[55,82.4,110,164.8],[43.65,65.4,87.3,130.8],[49,73.4,98,146.8],[41.2,61.7,82.4,123.5]]
out=np.zeros_like(t)
seg=T/4
for i,ch in enumerate(chords):
    env=np.clip(1-np.abs((t-(i+0.5)*seg)/(seg*0.75)),0,1)**0.7
    for f in ch:
        out+=env*(np.sin(2*np.pi*f*t)+0.3*np.sin(2*np.pi*f*2.003*t))*(0.6+0.4*np.sin(2*np.pi*0.13*t+f))
shim=np.sin(2*np.pi*880*t)*np.exp(-((t%4)/1.5))*0.05
out=out/np.abs(out).max()*0.9+shim
fade=np.minimum(1,np.minimum(t/1.5,(T-t)/1.5))
out*=fade
sf.write("music.wav",np.stack([out,out],1).astype(np.float32),sr)
