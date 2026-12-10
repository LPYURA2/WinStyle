import signal
import subprocess
import unittest
from pathlib import Path
from pecheck import Image,Rejected
from ws04d.embed import inspect_fixture,dll_fixture,APIS

RAW=Path('build/ws04d/fixture.exe').read_bytes()
DLL=Path('build/dependency.dll').read_bytes()

class DynamicDLL(unittest.TestCase):
    def child(self,mode):
        return subprocess.run(['build/ws04d/child',mode],stdin=subprocess.DEVNULL,
                              capture_output=True,close_fds=True,timeout=5,
                              env={'LC_ALL':'C'})
    def test_lifecycle(self):
        r=self.child('normal')
        self.assertEqual(r.returncode,0,(r.stdout,r.stderr))
    def test_last_reference_revokes_execution(self):
        self.assertEqual(self.child('stale').returncode,-signal.SIGSEGV)
    def test_policy(self):
        self.assertEqual(self.child('policy').returncode,0)
    def test_recovery(self):
        self.assertEqual(self.child('stale').returncode,-signal.SIGSEGV)
        self.assertEqual(self.child('normal').returncode,0)
    def test_imports(self):
        self.assertEqual({s for _,s,_,_ in Image(RAW).import_slots},set(APIS))
        self.assertEqual(set(inspect_fixture(RAW)[-1]),set(APIS))
    def test_export(self):
        data,code,entry=dll_fixture(DLL)
        self.assertLess(code,code+4096)
        self.assertTrue(code<=entry<code+4096<=len(data))
    def test_bad_dll(self):
        with self.assertRaises(Rejected): dll_fixture(DLL[:64])
    def test_unknown_mode(self):
        self.assertEqual(self.child('unknown').returncode,64)
