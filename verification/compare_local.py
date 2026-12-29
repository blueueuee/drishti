"""Synthetic-only local comparison. Run from repository root with PYTHONPATH=."""
import json, tempfile, time
from pathlib import Path
from test_independent import DOMAINS, scenario
from reviewer import package
from advisor import _request
for domain in ('F1','F6','F9'):
    data=scenario(domain,32,False)
    with tempfile.TemporaryDirectory() as tmp:
        for k,v in data.items():
            (Path(tmp)/(k+'.json')).write_text(json.dumps(v))
        for tag in [None,'qwen3:0.6b']:
            d=package(tmp,50,model=tag)
            p=d['planning'] or {}
            print(json.dumps(dict(case=domain, mode=tag or "symbolic",correct=d['classes']==[domain] and d['status']=='diagnosed',
                reads=len(d['trace']),ms=d['usage']['elapsed_ms'],calls=p.get('calls',0),tokens=p.get('tokens',0),
                choices=[r['status'] for r in p.get('rounds',[])],applied=d['approval']['applied'])),flush=True)
        prompt='Return JSON with one key class with the single most likely class. '+str(dict(F1='pipeline',F2='schema',F3='SQL',F4='cloud',F5='access',F6='infrastructure',F7='API',F8='quality',F9='application'))+' Evidence: '+json.dumps({k:data[k] for k in ('logs','profiles','changes','signal')},separators=(',',':'))
        t=time.monotonic()
        ans,receipt=_request('qwen3:0.6b',prompt,25)
        print(json.dumps(dict(case=domain, mode='model-only',correct=(ans or {}).get('class')==domain,ms=round(1000*(time.monotonic()-t)),calls=1,tokens=receipt['tokens'],valid=bool(ans and ans.get('class') in DOMAINS))),flush=True)
