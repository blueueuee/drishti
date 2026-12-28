"""Create portable incident packages in a NEW trusted output directory."""
import argparse
import json
from collections import Counter
from pathlib import Path
from reviewer import offline, package
from server import catalog


def generate(cases,out,budget=50):
    out=Path(out).resolve()
    if any(p.resolve()==out or p.resolve() in out.parents for p in cases.values()):
        raise PermissionError('Keep outputs outside all investigated folders')
    out.mkdir(parents=True,exist_ok=False)
    rows=[]
    for key,path in cases.items():
        folder=out/key
        folder.mkdir(parents=True,exist_ok=False)
        d=package(path,budget)
        d['source_key']=key
        trace={k:d[k] for k in ('package_id','incident_id','trace','updates','hypotheses','evidence','usage','advisor')}
        for name,obj in [('approval',d),('trace',trace)]:
            (folder/(name+'.json')).write_text(json.dumps(obj,indent=2),encoding='utf8')
        (folder/'review.html').write_text(offline(d),encoding='utf8')
        plans=d['recommendation']['plans']
        if any(not p[k] for p in plans for k in ('action','risks','impact','validation','rollback','refs')):
            raise ValueError('incomplete plan')
        rows.append(dict(case=key,status=d['status'],confidence=d['confidence'],plans=len(plans),
                         disposition=d['recommendation']['disposition'],**d['usage']))
    totals=dict(incidents=len(rows),statuses=dict(Counter(r['status'] for r in rows)),
                responses=dict(Counter(r['disposition'] for r in rows)),
                **{key:sum(r[key] for r in rows) for key in
                   ('plans','tool_calls','tokens','external_calls','local_model_calls','integrity_scans','integrity_bytes','elapsed_ms')})
    (out/'usage.json').write_text(json.dumps(dict(totals=totals,incidents=rows),indent=2),encoding='utf8')
    print(json.dumps(totals,indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--snapshot',type=Path)
    parser.add_argument('--out',type=Path,default=Path('round2-reports'))
    parser.add_argument('--budget',type=int,default=50)
    args=parser.parse_args()
    generate({'external':args.snapshot} if args.snapshot else catalog(),args.out,args.budget)
