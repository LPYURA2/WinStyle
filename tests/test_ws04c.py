import subprocess
import unittest
from pebind import ROOT
from ws04c.embed import prepare

class LinkedExecution(unittest.TestCase):
    def child(self,mode):
        return subprocess.run(['build/ws04c/child',mode],stdin=subprocess.DEVNULL,
                              capture_output=True,close_fds=True,timeout=5,
                              env={'LC_ALL':'C'})
    def check(self,mode):
        r=self.child(mode)
        self.assertEqual(r.returncode,0,(mode,r.stdout,r.stderr))
    def test_relocated_exe_calls_dll(self):
        self.check('direct')
    def test_transitive_dll_execution(self):
        self.check('graph')
    def test_cyclic_dll_execution(self):
        self.check('ring')
    def test_collision_preserves_mapping(self):
        self.check('collision')
    def test_syscall_boundary(self):
        self.check('policy')
    def test_recovery(self):
        self.check('collision')
        self.check('direct')
    def test_relocation_and_bindings(self):
        result,meta,_=prepare('direct')
        root=dict(result.images)[ROOT]
        self.assertNotEqual(root.base,meta[ROOT].base)
        self.assertEqual(root.relocations,1)
        self.assertEqual(len(result.patches),1)
        self.assertFalse(result.execution_allowed)
        graph,_,_=prepare('graph')
        self.assertEqual(len(graph.patches),2)
        ring,_,_=prepare('ring')
        self.assertEqual(len(ring.patches),3)
    def test_unknown_mode(self):
        self.assertEqual(self.child('unknown').returncode,64)
