import random,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from wswindows import WindowService,WindowError
r=random.Random(70702);b=WindowService();s=b.session();handles=[];ok=bad=0
for i in range(10000):
    op=r.randrange(8);h=r.choice(handles) if handles and r.randrange(4) else -1
    try:
        if op==0:
            h=b.create(s,'fixture',r.randrange(-2,17),r.randrange(-2,17));handles.append(h)
        elif op==1:b.fill(s,h,r.randrange(-20,20),r.randrange(-20,20),r.randrange(-2,20),r.randrange(-2,20),r.randrange(-2,0x1000002))
        elif op==2:b.resize(s,h,r.randrange(-2,17),r.randrange(-2,17))
        elif op==3:b.invalidate(s,h)
        elif op==4:b.next_message(s)
        elif op==5:b.destroy(s,h);handles.remove(h)
        elif op==6:b.show(s,h,bool(r.randrange(2)))
        else:
            w,y,p=b.host_snapshot(h);assert len(p)==w*y*4
        ok+=1
    except WindowError:bad+=1
    assert b.counts()[0]==1 and b.counts()[1]==len(handles)
b.close_session(s);assert b.counts()==(0,0,0)
print(f'window fuzz: 10000 operations; accepted={ok}, rejected={bad}, 0 unexpected exceptions')
