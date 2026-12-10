import os
import tempfile
import unittest
from pathlib import Path
from wsfiles import FileBroker,Grant,FileError,READ,WRITE,split_path

class SharedFiles(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.docs=self.root/'Documents'; self.docs.mkdir()
        self.other=self.root/'Projects'; self.other.mkdir()
        self.runtime=self.root/'Runtime';self.runtime.mkdir()
        self.runtime.joinpath('engine.dll').write_bytes(b'engine')
        self.b=FileBroker()
        self.sid=self.b.open_session([
            Grant('C',('Users','Alice','Documents'),str(self.docs),READ|WRITE),
            Grant('D',('Projects',),str(self.other),READ|WRITE),
            Grant('C',('WinStyle','Runtime'),str(self.runtime),READ)])
        self.addCleanup(self.b.close_session,self.sid)
        self.path=r'C:\Users\Alice\Documents\project.txt'
    def test_native_and_windows_same_file(self):
        h=self.b.open(self.sid,self.path,READ|WRITE,create=True)
        self.assertEqual(self.b.write(self.sid,h,b'project'),7)
        self.b.sync(self.sid,h)
        self.assertEqual((self.docs/'project.txt').read_bytes(),b'project')
        self.b.close(self.sid,h)
        (self.docs/'project.txt').write_bytes(b'native edit')
        h=self.b.open(self.sid,self.path)
        self.assertEqual(self.b.read(self.sid,h,100),b'native edit')
    def test_other_volume(self):
        self.b.mkdir(self.sid,r'D:\Projects\Music')
        h=self.b.open(self.sid,r'd:\Projects\Music\track.flp',WRITE,create=True)
        self.b.write(self.sid,h,b'fixture')
        self.assertEqual((self.other/'Music'/'track.flp').read_bytes(),b'fixture')
    def test_runtime_readonly(self):
        p=r'C:\WinStyle\Runtime\engine.dll'
        with self.assertRaises(FileError): self.b.open(self.sid,p,WRITE)
        h=self.b.open(self.sid,p)
        self.assertEqual(self.b.read(self.sid,h,100),b'engine')
        with self.assertRaises(FileError): self.b.write(self.sid,h,b'x')
    def test_not_granted(self):
        for p in (r'C:\Users\Bob\Documents\x',r'C:\System\x',r'E:\Projects\x',r'C:\Users\Alice\Documents2\x'):
            with self.assertRaises(FileError): self.b.open(self.sid,p)
    def test_reject_ambiguous_paths(self):
        for p in (r'C:relative',r'\\server\share\x',r'\\?\C:\file',r'C:\x\..\y',r'C:\x\.\y',r'C:\x\\y',r'C:\x\NUL.txt',r'C:\x\file:stream',r'C:\x\trail.',r'C:\x\trail ',r'C:\x\COM¹.log',r'C:\x\bad*'):
            with self.assertRaises(FileError,msg=p): split_path(p)
    def test_symlink_leaf(self):
        target=self.root/'private';target.write_bytes(b'private')
        (self.docs/'project.txt').symlink_to(target)
        with self.assertRaises(OSError): self.b.open(self.sid,self.path)
    def test_symlink_directory(self):
        (self.docs/'link').symlink_to(self.other,target_is_directory=True)
        with self.assertRaises(OSError): self.b.open(self.sid,r'C:\Users\Alice\Documents\link\x',WRITE,create=True)
        self.assertFalse((self.other/'x').exists())
    def test_hardlink_rejected(self):
        target=self.root/'private';target.write_bytes(b'private')
        os.link(target,self.docs/'project.txt')
        with self.assertRaises(FileError): self.b.open(self.sid,self.path,WRITE)
        self.assertEqual(target.read_bytes(),b'private')
    def test_fifo_rejected(self):
        os.mkfifo(self.docs/'project.txt')
        with self.assertRaises(FileError): self.b.open(self.sid,self.path)
    def test_other_session(self):
        other=self.b.open_session([Grant('D',('Projects',),str(self.other),READ)])
        try:
            h=self.b.open(self.sid,self.path,READ|WRITE,create=True)
            with self.assertRaises(FileError): self.b.read(other,h,1)
            with self.assertRaises(FileError): self.b.close(other,h)
        finally:self.b.close_session(other)
    def test_handle_cleanup(self):
        other=self.b.open_session([Grant('D',('Projects',),str(self.other),READ|WRITE)])
        h=self.b.open(other,r'D:\Projects\x',WRITE,create=True)
        self.b.close_session(other)
        self.assertEqual(self.b.counts(),(1,0))
        with self.assertRaises(FileError): self.b.write(other,h,b'x')
    def test_exclusive_create_and_seek(self):
        h=self.b.open(self.sid,self.path,READ|WRITE,create=True)
        self.b.write(self.sid,h,b'abcdef')
        self.b.seek(self.sid,h,2)
        self.assertEqual(self.b.read(self.sid,h,2),b'cd')
        with self.assertRaises(FileExistsError): self.b.open(self.sid,self.path,WRITE,create=True)
        self.assertEqual((self.docs/'project.txt').read_bytes(),b'abcdef')
    def test_unicode(self):
        p=r'C:\Users\Alice\Documents\Музыка.txt'
        h=self.b.open(self.sid,p,WRITE,create=True)
        self.b.write(self.sid,h,b'hello')
        self.assertEqual((self.docs/'Музыка.txt').read_bytes(),b'hello')
    def test_longest_grant_readonly(self):
        sub=self.docs/'Private';sub.mkdir()
        s=self.b.open_session([Grant('C',('Docs',),str(self.docs),READ|WRITE),
                               Grant('C',('Docs','Private'),str(sub),READ)])
        try:
            with self.assertRaises(FileError): self.b.open(s,r'C:\Docs\Private\x',WRITE,create=True)
        finally:self.b.close_session(s)
    def test_directory_capability_pinned(self):
        moved=self.root/'Moved'
        self.docs.rename(moved)
        self.docs.mkdir()
        h=self.b.open(self.sid,self.path,WRITE,create=True)
        self.b.write(self.sid,h,b'old root')
        self.assertEqual((moved/'project.txt').read_bytes(),b'old root')
        self.assertFalse((self.docs/'project.txt').exists())
