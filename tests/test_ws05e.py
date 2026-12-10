import subprocess
import unittest
from pathlib import Path
from ws05e.embed import prepare,APIS
from pecheck import Image,Rejected

class ThreadLifecycle(unittest.TestCase):
    def child(self,mode):
        return subprocess.run(['build/ws05e/child',mode],capture_output=True,timeout=5,env={'LC_ALL':'C'})
    def test_create_wait_exit_close(self):
        self.assertEqual(self.child('normal').returncode,0)
    def test_repeat(self):
        for _ in range(5): self.assertEqual(self.child('normal').returncode,0)
    def test_imports_and_callback(self):
        raw=Path('build/ws05e/fixture.exe').read_bytes()
        self.assertEqual({s for _,s,_,_ in Image(raw).import_slots},set(APIS))
        _,_,code,span,slots,callback=prepare(raw)
        self.assertEqual(set(slots),set(APIS))
        self.assertTrue(code<=callback<code+span)
    def test_unknown_import(self):
        raw=Path('build/ws05e/fixture.exe').read_bytes()
        bad=raw.replace(b'CreateThread\0',b'BadateThread\0')
        self.assertNotEqual(bad,raw)
        with self.assertRaises(Rejected):prepare(bad)
    def test_unknown_mode(self):
        self.assertEqual(self.child('external.exe').returncode,64)
