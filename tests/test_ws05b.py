import unittest
import subprocess
from pathlib import Path
from pecheck import Image,Rejected
from runtime.profile import inspect_fixture
from ws05b.embed import APIS
from ws05a.embed import APIS as BASE
from ws05b.broker import run,CHILD
from wsresources import ResourceTable
from wsbroker import ProtocolError

class ProcessContext(unittest.TestCase):
    def test_context_and_existing_apis(self):
        r=run()
        self.assertEqual(r.remaining,(0,0))
        self.assertGreater(r.requests,0)
    def test_repeat(self):
        for _ in range(3): self.assertEqual(run().remaining,(0,0))
    def test_imports(self):
        raw=Path('build/ws05b/fixture.exe').read_bytes()
        self.assertEqual({s for _,s,_,_ in Image(raw).import_slots},set(APIS))
        self.assertEqual(len(APIS),17)
        self.assertEqual(set(inspect_fixture(raw,APIS)[-1]),set(APIS))
    def test_shared_profile(self):
        raw=Path('build/ws05a/fixture.exe').read_bytes()
        self.assertEqual(set(inspect_fixture(raw,BASE)[-1]),set(BASE))
        with self.assertRaises(Rejected): inspect_fixture(raw,APIS)
    def test_unknown_import(self):
        raw=Path('build/ws05b/fixture.exe').read_bytes()
        bad=raw.replace(b'GetLastError\0',b'BadLastError\0')
        self.assertNotEqual(raw,bad)
        with self.assertRaises(Rejected): inspect_fixture(bad,APIS)
    def test_cleanup(self):
        t=ResourceTable()
        for mode in ('trap','readonly','stale'):
            with self.assertRaises(ProtocolError): run(mode,table=t)
            self.assertEqual(t.counts(),(0,0))
    def test_policy(self):
        r=subprocess.run([str(CHILD),'policy'],capture_output=True,timeout=5,env={'LC_ALL':'C'})
        self.assertEqual(r.returncode,0,r.stderr)
    def test_unknown_mode(self):
        with self.assertRaises(ValueError): run('external.exe')
