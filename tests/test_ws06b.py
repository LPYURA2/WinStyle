import tempfile
import subprocess
import unittest
from pathlib import Path
from pecheck import Image
from wsfiles import FileBroker,Grant,READ,WRITE
from wsbroker import ProtocolError
from ws06b.embed import APIS,prepare
from ws06b.broker import run,Session,packet,PACKET,OPEN,READ_FILE,WRITE_FILE,CLOSE_FILE,DONE

class FileAPI(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup)
        self.root=Path(t.name)
        self.docs=self.root/'Documents';self.docs.mkdir()
        self.projects=self.root/'Projects';self.projects.mkdir()
        self.runtime=self.root/'Runtime';self.runtime.mkdir()
        (self.projects/'native.txt').write_bytes(b'native file')
        (self.runtime/'engine.dll').write_bytes(b'engine')
        self.grants=[Grant('C',('Documents',),str(self.docs),READ|WRITE),
                     Grant('D',('Projects',),str(self.projects),READ|WRITE),
                     Grant('C',('WinStyle','Runtime'),str(self.runtime),READ)]
    def test_real_pe_shared_files(self):
        result=run(self.grants)
        self.assertEqual(result.remaining,(0,0))
        self.assertEqual((self.docs/'project.txt').read_bytes(),b'WinStyle project')
        self.assertEqual((self.projects/'track.flp').read_bytes(),b'native file')
        self.assertEqual((self.runtime/'engine.dll').read_bytes(),b'engine')
    def test_trap_cleanup(self):
        table=FileBroker()
        with self.assertRaises(ProtocolError):run(self.grants,'trap',table=table)
        self.assertEqual(table.counts(),(0,0))
        self.assertTrue((self.docs/'project.txt').exists())
        (self.docs/'project.txt').unlink()
        self.assertEqual(run(self.grants,table=table).remaining,(0,0))
    def test_policy(self):
        p=subprocess.run(['build/ws06b/child','policy'],capture_output=True,timeout=5)
        self.assertEqual(p.returncode,0,p.stderr)
    def test_imports(self):
        raw=Path('build/ws06b/fixture.exe').read_bytes()
        self.assertEqual({s for _,s,_,_ in Image(raw).import_slots},set(APIS))
        self.assertEqual(set(prepare(raw)[-1]),set(APIS))
    def test_session_handle_ownership(self):
        t=FileBroker();a=Session(t,self.grants);b=Session(t,self.grants)
        try:
            h=PACKET.unpack(a.dispatch(packet(OPEN,1,3,1,b'C:\\Documents\\x')))[5]
            self.assertEqual(PACKET.unpack(b.dispatch(packet(READ_FILE,1,h,1)))[4],6)
            self.assertEqual(PACKET.unpack(a.dispatch(packet(WRITE_FILE,2,h,1,b'z')))[4],0)
            self.assertEqual(PACKET.unpack(a.dispatch(packet(CLOSE_FILE,3,h)))[4],0)
        finally:a.close();b.close()
        self.assertEqual(t.counts(),(0,0))
    def test_invalid_framing(self):
        t=FileBroker();s=Session(t,self.grants)
        try:
            for q in (packet(OPEN,2,1,0,b'C:\\Documents\\x'),packet(WRITE_FILE,1,2,257),packet(OPEN,1,1,0,b'x\0y'),packet(READ_FILE,1,1,1,b'x')):
                with self.assertRaises(ProtocolError):s.dispatch(q)
            self.assertEqual(s.seq,0)
        finally:s.close()
    def test_done_leak(self):
        t=FileBroker();s=Session(t,self.grants)
        try:
            s.dispatch(packet(OPEN,1,3,1,b'C:\\Documents\\x'))
            with self.assertRaises(ProtocolError):s.dispatch(packet(DONE,2,42))
        finally:s.close()
        self.assertEqual(t.counts(),(0,0))
    def test_unknown_mode(self):
        with self.assertRaises(ValueError):run(self.grants,'external.exe')
