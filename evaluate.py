"""Run the fixture suite with and without producer selection."""
import json
import platform
from pathlib import Path
from drishti import investigate,export

def evaluate():
    expected=json.loads(Path('expected.json').read_text())
    results=[]
    for case,codes in expected.items():
        folder=Path('samples')/case
        for mode in ('adaptive','latest'):
            d=investigate(folder,mode=mode)
            if mode=='adaptive': export(d,folder,Path('generated')/case)
            expected_status={'10':'false alarm','11':'inconclusive','14':'inconclusive'}.get(case,'diagnosed')
            ok=sorted(d['classes'])==sorted(codes) and d['status']==expected_status
            results.append(dict(case=case,mode=mode,match=ok,status=d['status'],classes=d['classes'],**d['usage']))
    for mode in ('adaptive','latest'):
        rows=[r for r in results if r['mode']==mode]
        print(mode, sum(r['match'] for r in rows),'of',len(rows),'matched,',sum(r['tool_calls'] for r in rows),'reads')
    Path('generated/measurements.json').write_text(json.dumps(dict(python=platform.python_version(),system=platform.system(),runs=results),indent=2))
    if any(not r['match'] for r in results if r['mode']=='adaptive'): raise SystemExit(1)

if __name__=='__main__': evaluate()
