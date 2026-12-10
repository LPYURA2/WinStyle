import subprocess
import unittest
from ws05c.embed import prepare
from pebind import ROOT
class DLLLifecycle(unittest.TestCase):
    def child(self,mode):
        return subprocess.run(['build/ws05c/child',mode],capture_output=True,timeout=5,env={'LC_ALL':'C'})
    def test_attach_detach(self):
        self.assertEqual(self.child('normal').returncode,0)
    def test_failed_attach_rollback(self):
        self.assertEqual(self.child('fail').returncode,0)
    def test_recovery(self):
        self.assertEqual(self.child('fail').returncode,0)
        self.assertEqual(self.child('normal').returncode,0)
    def test_order(self):
        for mode in ('normal','fail'):
            result,meta,order=prepare(mode)
            self.assertEqual(order,['leaf.dll','top.dll',ROOT])
            self.assertEqual(len(result.patches),2)
            self.assertTrue(all(i.entry for i in meta.values()))
    def test_unknown_mode(self):
        self.assertEqual(self.child('external.exe').returncode,64)
