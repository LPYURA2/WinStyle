import signal
import subprocess
import unittest
from pathlib import Path
from pecheck import Image,Rejected
from ws04b.embed import inspect_fixture,APIS

RAW=Path('build/ws04b/fixture.exe').read_bytes()

class MemoryAPI(unittest.TestCase):
    def child(self,mode):
        return subprocess.run(['build/ws04b/child',mode],stdin=subprocess.DEVNULL,
                              capture_output=True,close_fds=True,timeout=5,
                              env={'LC_ALL':'C'})
    def test_real_pe(self):
        r=self.child('normal')
        self.assertEqual(r.returncode,0,(r.stdout,r.stderr))
    def test_readonly_fault(self):
        self.assertEqual(self.child('readonly').returncode,-signal.SIGSEGV)
    def test_released_fault(self):
        self.assertEqual(self.child('released').returncode,-signal.SIGSEGV)
    def test_policy(self):
        self.assertEqual(self.child('policy').returncode,0)
    def test_recovery(self):
        self.assertEqual(self.child('released').returncode,-signal.SIGSEGV)
        self.assertEqual(self.child('normal').returncode,0)
    def test_imports(self):
        self.assertEqual({s for _,s,_,_ in Image(RAW).import_slots},set(APIS))
        self.assertEqual(set(inspect_fixture(RAW)[-1]),set(APIS))
    def test_bad_import(self):
        bad=RAW.replace(b'VirtualFree\0',b'VirtualFake\0')
        self.assertNotEqual(bad,RAW)
        with self.assertRaises(Rejected): inspect_fixture(bad)
    def test_unknown_mode(self):
        self.assertEqual(self.child('unknown').returncode,64)
