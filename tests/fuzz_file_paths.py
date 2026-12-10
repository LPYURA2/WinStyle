import random
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from wsfiles import split_path,FileError
r=random.Random(60601)
accepted=rejected=0
base=r'C:\Users\Alice\Documents\project.txt'
for i in range(10000):
    if i%10==0:p=base
    else:
        p=list(base)
        for _ in range(r.randrange(1,5)):
            j=r.randrange(len(p)+1)
            p[j:j+1]=[r.choice(['\\','/','.',':',' ','\0','*','x','Ж','\ud800','NUL','..'])]
        p=''.join(p)
    try:
        drive,parts=split_path(p)
        assert drive in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'
        assert all(s and s not in ('.','..') and not s.endswith((' ','.')) and ':' not in s and '\0' not in s for s in parts)
        assert split_path(drive+':\\'+'\\'.join(parts))==(drive,parts)
        accepted+=1
    except FileError:rejected+=1
assert accepted+rejected==10000
print(f'file path fuzz: 10000 cases; accepted={accepted}, rejected={rejected}, 0 unexpected exceptions')
