import random,sys,struct
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from wsaudio import AudioService,AudioError,PCM
from wsmixer import Mixer,MemorySink,UNITY
r=random.Random(80802);a=AudioService();s=a.session();m=Mixer(a);sink=MemorySink(PCM(44100,2),64)
hs={};ok=bad=0
for i in range(10000):
    op=r.randrange(9);h=r.choice(list(hs)) if hs and r.randrange(4) else -1
    try:
        if op==0:
            c=r.choice((1,2,3));h=a.open(s,PCM(44100,c));hs[h]=c
        elif op==1:
            c=hs.get(h,2);a.write(s,h,bytes(r.randrange(256) for _ in range(r.randrange(1,10)*c*2)))
        elif op==2:m.attach(h,gain=r.randrange(-2,UNITY+2))
        elif op==3:m.configure(h,gain=r.randrange(-2,UNITY+2),muted=bool(r.randrange(2)))
        elif op==4:m.detach(h)
        elif op==5:
            n=r.randrange(-1,20);b=m.render(n);assert len(b.data)==4*n;sink.submit(b)
        elif op==6:a.reset(s,h)
        elif op==7:a.close(s,h);del hs[h]
        else:sink.read(r.randrange(20))
        ok+=1
    except AudioError:bad+=1
    assert a.counts()[1]==len(hs)
a.close_session(s);m.render(1);assert a.counts()==(0,0,0) and m.counts()==0
print(f'audio mixer fuzz: 10000 operations; accepted={ok}, rejected={bad}, 0 unexpected exceptions')
