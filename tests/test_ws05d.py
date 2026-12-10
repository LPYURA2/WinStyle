import subprocess
import unittest
from pathlib import Path
from pecheck import Image,Rejected
from ws05d.embed import prepare,APIS
class Threads(unittest.TestCase):
    def child(self,mode):
        return subprocess.run(['build/ws05d/child',mode],capture_output=True,timeout=5,
                              env={'LC_ALL':'C'})
    def test_two_real_threads_and_tls(self):
        r=self.child('normal')
        self.assertEqual(r.returncode,0,r.stderr)
    def test_each_thread_filtered(self):
        self.assertEqual(self.child('policy').returncode,0)
    def test_repeat(self):
        for _ in range(5): self.assertEqual(self.child('normal').returncode,0)
    def test_imports(self):
        raw=Path('build/ws05d/fixture.exe').read_bytes()
        self.assertEqual({s for _,s,_,_ in Image(raw).import_slots},set(APIS))
        self.assertEqual(set(prepare(raw)[-1]),set(APIS))
    def test_unknown_import(self):
        raw=Path('build/ws05d/fixture.exe').read_bytes()
        bad=raw.replace(b'TlsAlloc\0',b'BadAlloc\0')
        self.assertNotEqual(bad,raw)
        with self.assertRaises(Rejected):prepare(bad)
    def test_unknown_mode(self):
        self.assertEqual(self.child('external.exe').returncode,64)
