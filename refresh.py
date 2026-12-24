"""Rebuild synthetic evidence and rerun evaluations in this project only."""
from pathlib import Path
import subprocess
import sys
import json
import platform
from collections import Counter
from alerts import investigate_batch
from drishti import investigate,export
from challenge import cases
from audit_eval import probes,sqlite_trials
from simulate import generate
from evaluate import evaluate
from benchmark import trials


def run(name,*args):
    result=subprocess.run([sys.executable,'-B',*args],capture_output=True,text=True,encoding='utf8')
    body=result.stdout+result.stderr
    if result.returncode: raise RuntimeError(body)
    (Path('generated')/name).write_text(body,encoding='utf8')
    print(name,'OK',flush=True)


def save(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(data,indent=2,sort_keys=True),encoding='utf8')


def stress():
    rows=[]
    for budget in (5,8,10,12,20,50):
        for mode in ('adaptive','fixed'):
            total=hits=reads=extra=0
            for name,path,classes,status in trials():
                d=investigate(path,budget,mode)
                total+=1
                hits+=int(d['status']==status and sorted(d['classes'])==sorted(classes))
                extra+=bool(set(d['classes'])-set(classes))
                reads+=d['usage']['tool_calls']
            rows.append(dict(budget=budget,mode=mode,hits=hits,total=total,extra=extra,reads=reads))
    save(Path('generated/budget_sweep.json'),rows)


def main():
    generate(Path('samples'))
    evaluate()
    for name,fn,budget in [('sqlite',sqlite_trials,12),('challenge',cases,50),('probes',probes,12)]:
        for key,data,*_ in fn():
            folder=Path('sample_extensions')/name/key
            for table,rows in data.items():
                save(folder/(table+'.json'),rows)
            export(investigate(folder,budget),folder,Path('generated')/name/key)
    export(investigate('samples/12'),'samples/12','results')
    batch=investigate_batch([Path('sample_extensions/sqlite')/s for s in ('fanout','fanout','recovered')])
    assert len(batch['duplicates'])==len(batch['recoveries'])==1
    save(Path('generated/alert_correlation.json'),batch)
    run('tests.txt','-m','unittest','-v')
    run('benchmark.txt','benchmark.py')
    run('sqlite_demo.txt','demo.py','--sqlite','--console')
    run('strict_evaluation.jsonl','audit_eval.py','--json')
    stress()
    reports=[json.loads(f.read_text(encoding='utf8')) for f in Path('generated').rglob('diagnosis.json')]
    print(len(reports),Counter(d['status'] for d in reports))
    print(platform.python_version(),platform.system(),sum(d['usage']['tool_calls'] for d in reports),'reads')


if __name__=='__main__':
    main()
