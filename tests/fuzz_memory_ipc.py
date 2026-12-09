"""Deterministic v2 framing mutations and independent per-page memory oracle."""
import random
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from wsevents import Session,packet,PACKET,CREATE,SET,RESET,WAIT,CLOSE,DONE
from wsresources import ResourceTable
from wsbroker import ProtocolError
from wsmemory import AddressSpace,MemoryErrorWS,PAGE,GRAN,NONE,READ,READWRITE

rng=random.Random(2026121004)
accepted=rejected=0
valid=packet(CREATE,1)
for i in range(10000):
    t=ResourceTable()
    s=Session(t)
    if i%10==0: raw=valid
    elif i%3==0: raw=rng.randbytes(rng.randrange(0,65))
    else:
        b=bytearray(valid)
        for _ in range(rng.randrange(1,6)):
            b[rng.randrange(len(b))]^=rng.randrange(1,256)
        raw=bytes(b)
    try:
        try:
            result=s.dispatch(raw)
            assert type(raw) is bytes and len(raw)==PACKET.size
            m,v,op,seq,a,b=PACKET.unpack(raw)
            assert (m,v,seq)==PACKET.unpack(valid)[:2]+(1,)
            assert op in (CREATE,SET,RESET,WAIT,CLOSE,DONE) and b==0
            assert op!=CREATE or a<=1
            assert op!=DONE or a==42
            assert PACKET.unpack(result)[:4]==(m,v,op,seq)
            accepted+=1
        except ProtocolError:
            assert s.seq==0 and t.counts()==(1,0)
            rejected+=1
    finally:
        s.close()
    assert t.counts()==(0,0)
print(f'IPC v2 fuzz: {accepted+rejected} cases; accepted={accepted}, rejected={rejected}, 0 unexpected exceptions')

m=AddressSpace(reserved_budget=GRAN,committed_budget=4*PAGE)
base=m.reserve(8*PAGE)
oracle={}
accepted=rejected=0
for _ in range(10000):
    idx=rng.randrange(8)
    addr=base+idx*PAGE
    op=rng.randrange(5)
    prot=rng.choice((NONE,READ,READWRITE))
    data=rng.randbytes(8)
    exists=idx in oracle
    ok=(op==0 and (exists or len(oracle)<4)) or op==1 or (op==2 and exists) or (op==3 and exists and oracle[idx][0]==READWRITE) or (op==4 and exists and oracle[idx][0]&READ)
    try:
        if op==0:
            m.commit(addr,PAGE,prot)
            assert ok
            if not exists: oracle[idx]=[prot,bytes(8)]
        elif op==1:
            m.decommit(addr,PAGE)
            oracle.pop(idx,None)
        elif op==2:
            old=m.protect(addr,PAGE,prot)
            assert ok and old==(oracle[idx][0],)
            oracle[idx][0]=prot
        elif op==3:
            m.write(addr,data)
            assert ok
            oracle[idx][1]=data
        else:
            actual=m.read(addr,8)
            assert ok and actual==oracle[idx][1]
        assert ok
        accepted+=1
    except MemoryErrorWS:
        assert not ok
        rejected+=1
    assert m.counts()==(1,8*PAGE,len(oracle)*PAGE)
m.close()
assert m.counts()==(0,0,0)
print(f'memory fuzz: {accepted+rejected} operations; accepted={accepted}, rejected={rejected}, 0 unexpected exceptions')
