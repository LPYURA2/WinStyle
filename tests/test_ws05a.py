import subprocess
import unittest
from pathlib import Path
from pecheck import Image
from wsresources import ResourceTable
from wsbroker import ProtocolError
from wsevents import packet,PACKET,CREATE,WAIT
from ws05a.embed import APIS,inspect_fixture
from ws05a.broker import CHILD,GET_PID,UnifiedSession,run

class UnifiedRuntime(unittest.TestCase):
    def test_all_subsystems(self):
        r=run()
        self.assertEqual(r.requests,10)
        self.assertEqual(r.remaining,(0,0))
    def test_imports(self):
        raw=Path('build/ws05a/fixture.exe').read_bytes()
        self.assertEqual(len(APIS),12)
        self.assertEqual({s for _,s,_,_ in Image(raw).import_slots},set(APIS))
        self.assertEqual(set(inspect_fixture(raw)[-1]),set(APIS))
    def test_pid_from_broker(self):
        t=ResourceTable()
        s=UnifiedSession(t,4321)
        try:
            self.assertEqual(PACKET.unpack(s.dispatch(packet(GET_PID,1)))[-2:],(0,4321))
            self.assertEqual(PACKET.unpack(s.dispatch(packet(CREATE,2)))[-2],0)
        finally: s.close()
    def test_pid_no_client_identity(self):
        t=ResourceTable()
        s=UnifiedSession(t,4321)
        try:
            with self.assertRaises(ProtocolError): s.dispatch(packet(GET_PID,1,999))
            self.assertEqual(s.seq,0)
        finally: s.close()
    def test_policy(self):
        p=subprocess.run([str(CHILD),'policy'],capture_output=True,timeout=5)
        self.assertEqual(p.returncode,0,p.stderr)
    def test_trap_cleanup(self):
        t=ResourceTable()
        with self.assertRaises(ProtocolError): run('trap',table=t)
        self.assertEqual(t.counts(),(0,0))
    def test_readonly_cleanup(self):
        t=ResourceTable()
        with self.assertRaises(ProtocolError): run('readonly',table=t)
        self.assertEqual(t.counts(),(0,0))
    def test_stale_cleanup(self):
        t=ResourceTable()
        with self.assertRaises(ProtocolError): run('stale',table=t)
        self.assertEqual(t.counts(),(0,0))
    def test_recovery(self):
        t=ResourceTable()
        for mode in ('trap','readonly','stale'):
            with self.assertRaises(ProtocolError): run(mode,table=t)
            self.assertEqual(run(table=t).remaining,(0,0))
    def test_no_external_command(self):
        with self.assertRaises(ValueError): run('/bin/sh')
