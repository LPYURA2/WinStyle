import unittest
from concurrent.futures import ThreadPoolExecutor
from wsmemory import AddressSpace,MemoryErrorWS,PAGE,GRAN,HIGH,NONE,READ,READWRITE

class MemoryModel(unittest.TestCase):
    def setUp(self):
        self.m=AddressSpace(reserved_budget=4*GRAN,committed_budget=4*PAGE)
    def test_reserve_rounding(self):
        a=self.m.reserve(1)
        self.assertEqual(a%GRAN,0)
        self.assertEqual(self.m.counts(),(1,PAGE,0))
    def test_preferred_collision(self):
        a=self.m.reserve(PAGE,2*GRAN)
        with self.assertRaises(MemoryErrorWS): self.m.reserve(PAGE,a)
        self.assertEqual(self.m.counts(),(1,PAGE,0))
    def test_first_fit(self):
        a=self.m.reserve(PAGE)
        b=self.m.reserve(PAGE)
        self.m.release(a)
        self.assertEqual(self.m.reserve(PAGE),a)
        self.assertEqual(b-a,GRAN)
    def test_zero_and_cross_page(self):
        a=self.m.reserve(2*PAGE)
        self.m.commit(a,2*PAGE)
        self.assertEqual(self.m.read(a,2*PAGE),bytes(2*PAGE))
        self.m.write(a+PAGE-2,b'ABCD')
        self.assertEqual(self.m.read(a+PAGE-2,4),b'ABCD')
    def test_uncommitted(self):
        a=self.m.reserve(PAGE)
        with self.assertRaises(MemoryErrorWS): self.m.read(a,1)
    def test_commit_idempotent(self):
        a=self.m.reserve(PAGE)
        self.m.commit(a,PAGE)
        self.m.write(a,b'A')
        self.m.commit(a,PAGE,NONE)
        self.assertEqual(self.m.read(a,1),b'A')
        self.assertEqual(self.m.counts(),(1,PAGE,PAGE))
    def test_decommit_recommit_zero(self):
        a=self.m.reserve(PAGE)
        self.m.commit(a,PAGE)
        self.m.write(a,b'A')
        self.m.decommit(a,PAGE)
        self.m.decommit(a,PAGE)
        with self.assertRaises(MemoryErrorWS): self.m.read(a,1)
        self.m.commit(a,PAGE)
        self.assertEqual(self.m.read(a,1),b'\0')
    def test_protect(self):
        a=self.m.reserve(2*PAGE)
        self.m.commit(a,2*PAGE)
        self.assertEqual(self.m.protect(a,2*PAGE,READ),(READWRITE,READWRITE))
        with self.assertRaises(MemoryErrorWS): self.m.write(a,b'A')
        self.assertEqual(self.m.read(a,1),b'\0')
        self.m.protect(a,PAGE,NONE)
        with self.assertRaises(MemoryErrorWS): self.m.read(a,1)
    def test_atomic_cross_page_write(self):
        a=self.m.reserve(2*PAGE)
        self.m.commit(a,2*PAGE)
        self.m.protect(a+PAGE,PAGE,READ)
        with self.assertRaises(MemoryErrorWS): self.m.write(a+PAGE-1,b'AB')
        self.assertEqual(self.m.read(a+PAGE-1,2),b'\0\0')
    def test_atomic_protect(self):
        a=self.m.reserve(2*PAGE)
        self.m.commit(a,PAGE)
        with self.assertRaises(MemoryErrorWS): self.m.protect(a,2*PAGE,NONE)
        self.m.write(a,b'A')
    def test_commit_budget_atomic(self):
        a=self.m.reserve(5*PAGE)
        with self.assertRaises(MemoryErrorWS): self.m.commit(a,5*PAGE)
        self.assertEqual(self.m.counts(),(1,5*PAGE,0))
    def test_reserve_budget(self):
        a=self.m.reserve(4*GRAN)
        with self.assertRaises(MemoryErrorWS): self.m.reserve(PAGE)
        self.m.release(a)
        self.assertEqual(self.m.counts(),(0,0,0))
    def test_bad_args(self):
        for size in (0,-1,True,1<<64):
            with self.assertRaises(MemoryErrorWS): self.m.reserve(size)
        for base in (1,HIGH,True,GRAN+PAGE):
            with self.assertRaises(MemoryErrorWS): self.m.reserve(PAGE,base)
        a=self.m.reserve(PAGE)
        for prot in (2,4,7,True):
            with self.assertRaises(MemoryErrorWS): self.m.commit(a,PAGE,prot)
        with self.assertRaises(MemoryErrorWS): self.m.commit(a+1,PAGE)
    def test_release_exact_base(self):
        a=self.m.reserve(2*PAGE)
        self.m.commit(a,2*PAGE)
        with self.assertRaises(MemoryErrorWS): self.m.release(a+PAGE)
        self.m.release(a)
        with self.assertRaises(MemoryErrorWS): self.m.read(a,1)
        self.assertEqual(self.m.counts(),(0,0,0))
    def test_separate_spaces(self):
        other=AddressSpace()
        a=self.m.reserve(PAGE)
        b=other.reserve(PAGE)
        self.assertEqual(a,b)
        self.m.commit(a,PAGE)
        other.commit(b,PAGE)
        self.m.write(a,b'X')
        self.assertEqual(other.read(b,1),b'\0')
    def test_close(self):
        a=self.m.reserve(PAGE)
        self.m.commit(a,PAGE)
        self.m.close()
        self.m.close()
        self.assertEqual(self.m.counts(),(0,0,0))
        with self.assertRaises(MemoryErrorWS): self.m.reserve(PAGE)
    def test_parallel(self):
        m=AddressSpace()
        def f(n):
            a=m.reserve(PAGE)
            m.commit(a,PAGE)
            m.write(a,bytes([n]))
            return a
        with ThreadPoolExecutor(max_workers=8) as pool:
            bases=list(pool.map(f,range(64)))
        self.assertEqual(len(set(bases)),64)
        self.assertEqual([m.read(a,1)[0] for a in bases],list(range(64)))
        m.close()
        self.assertEqual(m.counts(),(0,0,0))
