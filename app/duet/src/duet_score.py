import numpy as np, wave
from pathlib import Path
f=Path(__file__).resolve().parent
rate=48000
song=np.zeros((int(rate*18.5),2))
rng=np.random.default_rng(83)
def put(t,v,pan=0):
    start=int(rate*t)
    n=min(len(v),len(song)-start)
    if n<=0:return
    song[start:start+n]+=v[:n,None]*np.array([1-pan*.7,1+pan*.7])
def tone(start,note,vol=.07,dec=.27,pan=0,mode=0):
    pitch=440*2**((note-69)/12)
    t=np.arange(int(rate*dec*5))/rate
    attack=[.004,.006,.032,.005][mode]
    p=np.pi*2*pitch*t
    if mode==0: v=np.sin(p+.04*np.sin(12*t))+.32*np.sin(p*2.002)*np.exp(-t*12)+.13*np.sin(p*3.01)*np.exp(-t*26)
    if mode==1: v=np.sin(p)+.22*np.sin(p*2.01)*np.exp(-t*4)+.18*np.sin(p*3.994)*np.exp(-t*3)
    if mode==2: v=np.sin(p+.07*np.sin(t*25))+.09*np.sin(p*3+.3)
    if mode==3: v=np.sin(p)+.42*np.sin(2*p)*np.exp(-t*14)+.16*np.sin(p*3)*np.exp(-t*25)
    put(start,v*(1-np.exp(-t/attack))*np.exp(-t/dec)*vol,pan)
def bloop(at,freq=380,vol=.14,d=.13,pan=.02,ratio=2.9):
    t=np.arange(int(rate*d))/rate
    w=np.cumsum(np.pi*2*(freq*(1+(ratio-1)*(t/d)**1.7))/rate)
    put(at,(np.sin(w)+.13*np.sin(2*w))*vol*np.exp(-t*2.3/d)*np.minimum(1,t/.004)*np.minimum(1,(d-t)/.014),pan)
def brush(t,d,vol,pan=0,div=20):
    v=np.convolve(rng.normal(size=int(d*rate)),np.hanning(div)/div,'same')
    put(t,v*np.sin(np.linspace(0,np.pi,len(v)))**2*vol,pan)
# Light swaying accompaniment. Two little answering phrases, a held breath, then the cadence.
beat=.448
chords=[(48,[60,64,67]),(43,[59,62,67]),(45,[60,64,69]),(41,[60,65,69]),
        (50,[62,65,69]),(43,[59,62,67]),(48,[60,64,67]),(47,[59,62,67]),
        (45,[60,64,69]),(43,[59,62,67]),(41,[60,65,69]),(43,[59,62,67]),(48,[60,64,67])]
for j,(bass,tri) in enumerate(chords):
    start=.16+j*beat*3
    if j in (7,9):continue
    tone(start,bass,.106,.266,-.19,3)
    tone(start+.018,bass+12,.034,.16,-.15)
    for b in (1,2):
        if j==12 and b==2:continue
        for k,n in enumerate(tri):
            tone(start+b*beat+k*.018+rng.uniform(-.01,.01),n,.044-(b-1)*.009,.116,.29-.12*k)
    if j in (0,3,5,8,10):
        for k,n in enumerate(tri[:2]):tone(start+.03,n,.023,.54,.25*k-.24,2)
mel=[(0,76),(1,79),(1.5,76),(2,72),(3.15,74),(4,71),(6,72),(7,76),(7.5,79),(8,81),(9,77),(10.5,76),(12,74),(13,77),(13.5,81),(14.5,79),(15,74),(16,71),(17.5,74),(18,76),(19,79),(19.5,76),(20,72),
 (24,81),(25,76),(26,72),(27,71),(30.5,72),(31,76),(31.5,79),(32,81),(33,79),(34,74),(35,71),(36,72),(36.5,76),(37,79),(38,84)]
for i,(u,n) in enumerate(mel):
    t=.16+beat*u
    tone(t,n,.084 if i%4==0 else .065,.19 if n<80 else .32,.12*np.sin(i),1 if i%4==0 or u>=36 else 0)
    tone(t+.018,n-12,.037,.206,-.15,2)
for j,n in enumerate([48,60,64,67,72]):tone(17.22+j*.029,n,.051,.51,.07*(j-2))
brush(1.93,.46,.082,-.33)
for t,p in [(2.49,310),(5.36,340),(5.46,680),(5.57,510),(8.43,620),(10.4,440),(14.01,700)]:bloop(t,p,.18,.15)
for i in range(22):
    bloop(rng.uniform(6.41,10.35),rng.uniform(316,970),rng.uniform(.014,.054),rng.uniform(.046,.135),rng.uniform(-.35,.35))
for t in [6.67,7.76,8.85]:brush(t,.63,.074,0,82)
tone(3.58,88,.095,.24,.39,1);tone(3.68,91,.06,.23,.38,1)
for t in [4.52,4.79]:brush(t,.14,.09,.42,36)
bloop(4.53,553,.086,.17,.45,.53)
bloop(5.72,326,.11,.195,-.2,2.12)
for j,n in enumerate([60,64,67,72,76,79,84,88,91]):
    tone(10.4+.075*j,n,.073,.58,.43*np.sin(j),1)
brush(10.04,1.08,.12,0,36);brush(12.84,.58,.113,0,24)
tone(12.81,84,.084,.28,0,1);bloop(12.84,650,.11,.077)
bloop(13.38,1000,.114,.48,-.13,.32)
for i,n in enumerate([76,81,84,88,91,93,88,84,81,79,76,72]):
    tone(14.04+.067*i,n,.067,.23,np.sin(i*2)*.48,1)
bloop(16.99,290,.071,.134,.27,2)
bloop(17.47,310,.072,.11,-.25,2)
tone(17.77,91,.079,.18,-.24,1)
raw=song.copy()
for d,g in [(.063,.125),(.127,.102),(.174,.091),(.257,.076),(.342,.058)]:
    m=int(rate*d);song[m:]+=raw[:-m,::-1]*g
song[-20160:]*=np.linspace(1,0,20160)[:,None]
song=np.tanh(song*2.35)
with wave.open(str(f/'duet.wav'),'wb') as w:
    w.setnchannels(2);w.setframerate(rate);w.setsampwidth(2);w.writeframes((song*28100).astype('<i2').tobytes())

