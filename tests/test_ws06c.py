import tempfile
import unittest
from pathlib import Path
from wsfiles import FileBroker,Grant,READ,WRITE
from ws06b.broker import Session,packet,PACKET,OPEN_W,WRITE_FILE,CLOSE_FILE,run
from wsbroker import ProtocolError
from wsregistry import Registry,RegistryError,REG_SZ,REG_BINARY,REG_DWORD
class UnicodeFiles(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup)
        self.root=Path(t.name)
        self.grants=[Grant('C',('Documents',),str(self.root),READ|WRITE)]
    def test_wide_ipc(self):
        t=FileBroker();s=Session(t,self.grants)
        try:
            path='C:\\Documents\\Музыка 🎵.txt'
            r=PACKET.unpack(s.dispatch(packet(OPEN_W,1,3,1,path.encode('utf-16-le')+b'\0\0')))
            self.assertEqual(r[4],0);h=r[5]
            self.assertEqual(PACKET.unpack(s.dispatch(packet(WRITE_FILE,2,h,3,b'abc')))[4],0)
            s.dispatch(packet(CLOSE_FILE,3,h))
            self.assertEqual((self.root/'Музыка 🎵.txt').read_bytes(),b'abc')
        finally:s.close()
    def test_wide_bad_surrogate(self):
        s=Session(FileBroker(),self.grants)
        try:
            with self.assertRaises(ProtocolError):s.dispatch(packet(OPEN_W,1,3,1,b'\x00\xd8\0\0'))
            self.assertEqual(s.seq,0)
        finally:s.close()
    def test_wide_traversal(self):
        s=Session(FileBroker(),self.grants)
        try:
            r=PACKET.unpack(s.dispatch(packet(OPEN_W,1,3,1,'C:\\Documents\\..\\x'.encode('utf-16-le')+b'\0\0')))
            self.assertEqual(r[4],5)
        finally:s.close()
    def test_real_pe_unicode(self):
        p=self.root/'Projects';p.mkdir();(p/'native.txt').write_bytes(b'native file')
        r=self.root/'Runtime';r.mkdir();(r/'engine.dll').write_bytes(b'engine')
        grants=self.grants+[Grant('D',('Projects',),str(p),3),Grant('C',('WinStyle','Runtime'),str(r),1)]
        self.assertEqual(run(grants).remaining,(0,0))
        self.assertEqual((self.root/'Музыка 🎵.txt').read_bytes(),b'native file')
class RegistryStorage(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup)
        self.path=Path(t.name)/'registry.sqlite'
        self.r=Registry(self.path);self.addCleanup(self.r.shutdown)
        self.s=self.r.session('Alice','App')
        self.h=self.r.open(self.s,r'Software\Settings',create=True)
    def test_persistence(self):
        self.r.set(self.s,self.h,'Theme',REG_SZ,'Тёмная\0'.encode('utf-16-le'))
        self.r.shutdown()
        r=Registry(self.path)
        try:
            s=r.session('Alice','App');h=r.open(s,r'software\settings')
            self.assertEqual(r.query(s,h,'THEME'),(REG_SZ,'Тёмная\0'.encode('utf-16-le')))
        finally:r.shutdown()
    def test_user_app_separation(self):
        self.r.set(self.s,self.h,'x',REG_BINARY,b'private')
        for u,a in [('Bob','App'),('Alice','Other')]:
            s=self.r.session(u,a)
            with self.assertRaises(RegistryError):self.r.open(s,r'Software\Settings')
            with self.assertRaises(RegistryError):self.r.query(s,self.h,'x')
            self.r.close_session(s)
    def test_readonly(self):
        self.r.set(self.s,self.h,'x',REG_BINARY,b'x')
        s=self.r.session('Alice','App',writable=False);h=self.r.open(s,r'Software\Settings')
        self.assertEqual(self.r.query(s,h,'x'),(REG_BINARY,b'x'))
        with self.assertRaises(RegistryError):self.r.set(s,h,'x',REG_BINARY,b'y')
        with self.assertRaises(RegistryError):self.r.open(s,'New',create=True)
        self.r.close_session(s)
    def test_update_delete(self):
        self.r.set(self.s,self.h,'',REG_DWORD,b'\x01\0\0\0')
        self.r.set(self.s,self.h,'',REG_BINARY,b'changed')
        self.assertEqual(self.r.query(self.s,self.h,''),(REG_BINARY,b'changed'))
        self.r.delete_value(self.s,self.h,'')
        with self.assertRaises(RegistryError):self.r.query(self.s,self.h,'')
    def test_bad_values_atomic(self):
        self.r.set(self.s,self.h,'x',REG_BINARY,b'good')
        for kind,data in [(REG_DWORD,b'x'),(REG_SZ,b'\0\xd8\0\0'),(REG_SZ,b'x\0'),(REG_BINARY,b'x'*65537),(99,b'')]:
            with self.assertRaises(RegistryError):self.r.set(self.s,self.h,'x',kind,data)
        self.assertEqual(self.r.query(self.s,self.h,'x'),(REG_BINARY,b'good'))
    def test_cleanup(self):
        self.r.close_session(self.s)
        self.assertEqual(self.r.counts(),(0,0))
        with self.assertRaises(RegistryError):self.r.query(self.s,self.h,'x')
    def test_invalid_key(self):
        for k in ('','A\\..\\B','A\\\\B','A/B','A\0B'):
            with self.assertRaises(RegistryError):self.r.open(self.s,k,create=True)
