"""Reproducible in-memory scoring. Temporary snapshots disappear on exit."""
import json
import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory
from challenge import cases
from drishti import investigate

def trials():
    independent=list(cases())
    if hashlib.sha256(json.dumps(independent,sort_keys=True).encode()).hexdigest()!='7e6bea41cf02f144db016e5e71fbd405da0678a13851dbe44a38c62fb80178a1':
        raise ValueError('Changed challenge suite')
    with TemporaryDirectory() as tmp:
        for i,(name,data,codes,status) in enumerate(independent):
            path=Path(tmp)/str(i)
            path.mkdir()
            for key,rows in data.items():
                (path/(key+'.json')).write_text(json.dumps(rows))
            yield name,path,codes,status

def score(suite,budget=50):
    for mode in ['adaptive','fixed','latest','single','eager']:
        hits=wrong=reads=0
        cases_list=[]
        for name,path,codes,status in suite():
            cases_list.append(name)
            d=investigate(path,budget,mode)
            ok=sorted(d['classes'])==sorted(codes) and d['status']==status
            hits+=ok
            wrong+=bool(set(d['classes'])-set(codes))
            reads+=len(d['trace'])
            if not ok and mode=='adaptive' and budget==50:
                print(name,codes,status,'->',d['classes'],d['status'],d['missing'])
        print(budget,mode,hits,'/',len(cases_list),'extra-class cases',wrong,'reads',reads)

def originals():
    for key,codes in json.loads(Path('expected.json').read_text()).items():
        status={'10':'false alarm','11':'inconclusive','14':'inconclusive'}.get(key,'diagnosed')
        yield key,Path('samples')/key,codes,status

if __name__=='__main__':
    print('Original examples')
    score(originals)
    print('Frozen challenge')
    for limit in [50,12]:
        score(trials,limit)
