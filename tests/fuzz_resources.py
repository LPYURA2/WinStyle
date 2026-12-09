"""Deterministic IPC mutation and resource-state checks; no guest execution."""
import random
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from wsbroker import answer, decode, frame, GET_PID, ProtocolError
from wsresources import ResourceTable, ResourceError, READ, SIGNAL, ALL

rng=random.Random(2026121003)
valid=frame(GET_PID)
accepted=rejected=0
for i in range(10000):
    if i%10==0:
        data=valid
    elif i%3==0:
        data=rng.randbytes(rng.randrange(0,33))
    else:
        b=bytearray(valid)
        for _ in range(rng.randrange(1,5)):
            b[rng.randrange(len(b))]^=rng.randrange(1,256)
        data=bytes(b)
    try:
        assert decode(answer(data,123))==123 and data==valid
        accepted+=1
    except ProtocolError:
        assert data!=valid
        rejected+=1
print(f'IPC fuzz: {accepted+rejected} cases; accepted={accepted}, rejected={rejected}, 0 unexpected exceptions')

t=ResourceTable(capacity=32)
sessions=[t.open_session() for _ in range(4)]
expected={}
states={}
next_object=0
accepted=rejected=0
for _ in range(10000):
    sid=rng.choice(sessions)
    op=rng.randrange(6)
    h=rng.choice(list(expected)) if expected and rng.randrange(3) else 0
    rights=rng.choice([READ,SIGNAL,ALL,0,4])
    state=bool(rng.randrange(2))
    owns=h in expected and expected[h][0]==sid
    valid_rights=rights in (READ,SIGNAL,ALL)
    can=False
    if op==0:
        can=valid_rights and len(expected)<32
    elif op==1:
        can=owns and valid_rights and expected[h][1]&rights==rights and len(expected)<32
    elif op==2:
        can=owns and bool(expected[h][1]&READ)
    elif op==3:
        can=owns and bool(expected[h][1]&SIGNAL)
    elif op==4:
        can=owns
    else:
        can=True
    try:
        if op==0:
            new=t.create_event(sid,signaled=state,rights=rights)
            assert can and new not in expected
            next_object+=1
            states[next_object]=state
            expected[new]=(sid,rights,next_object)
        elif op==1:
            new=t.duplicate(sid,h,rights)
            assert can and new not in expected
            expected[new]=(sid,rights,expected[h][2])
        elif op==2:
            assert t.query(sid,h)==states[expected[h][2]] if can else not t.query(sid,h)
            assert can
        elif op==3:
            t.set(sid,h,state)
            assert can
            states[expected[h][2]]=state
        elif op==4:
            t.close(sid,h)
            assert can
            del expected[h]
        else:
            t.close_session(sid)
            expected={k:v for k,v in expected.items() if v[0]!=sid}
            sessions[sessions.index(sid)]=t.open_session()
        assert can
        accepted+=1
    except ResourceError:
        assert not can
        rejected+=1
    assert t.counts()==(4,len(expected))
for sid in sessions:
    t.close_session(sid)
assert t.counts()==(0,0)
print(f'resource fuzz: {accepted+rejected} operations; accepted={accepted}, rejected={rejected}, 0 unexpected exceptions')
