import subprocess
import unittest
from pathlib import Path
from pecheck import Image

class HostBoundary(unittest.TestCase):
    def check_mode(self, mode):
        result=subprocess.run(['build/ws03c/child',mode],
                              stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE,timeout=5,
                              close_fds=True,env={'LC_ALL':'C'})
        self.assertEqual(result.returncode,0,(mode,result.stdout,result.stderr))
        self.assertEqual(result.stdout,b'PASS\n')
        self.assertEqual(result.stderr,b'')
    def test_guest_api_and_direct_syscall(self):
        self.check_mode('guest')
    def test_files(self):
        self.check_mode('files')
    def test_network(self):
        self.check_mode('network')
    def test_memory_permissions(self):
        self.check_mode('memory')
    def test_fd_argument(self):
        self.check_mode('fd')
    def test_native_pid(self):
        self.check_mode('pid')
    def test_x32(self):
        self.check_mode('x32')
    def test_recovery(self):
        self.check_mode('files')
        self.check_mode('guest')
    def test_real_pe_import(self):
        raw=Path('build/ws03c/fixture.exe').read_bytes()
        self.assertEqual(Image(raw).import_refs,[('kernel32.dll',('GetCurrentProcessId',))])
    def test_reject_unknown_mode(self):
        result=subprocess.run(['build/ws03c/child','unknown'],capture_output=True,timeout=5)
        self.assertEqual(result.returncode,64)
