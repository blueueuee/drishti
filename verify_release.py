"""Offline checks on newly generated approval packages. No service or journal."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from release import generate
from remediation import verify
from reviewer import offline
from server import catalog


def check(root, cases):
    def require(value, message):
        if not value:
            raise ValueError(message)
    records = json.loads((root/'usage.json').read_text(encoding='utf8'))
    require(set(cases)=={r['case'] for r in records['incidents']}, 'inventory')
    require(len(cases)==len(records['incidents'])==records['totals']['incidents'], 'case totals')
    for name in cases:
        directory = root/name
        report = json.loads((directory/'approval.json').read_text(encoding='utf8'))
        trace = json.loads((directory/'trace.json').read_text(encoding='utf8'))
        require(report['source_key']==name, name)
        for key in ('package_id','incident_id','trace','updates','hypotheses','evidence','usage','advisor'):
            require(report[key]==trace[key], f'{name} differs in {key}')
        require((directory/'review.html').read_text(encoding='utf8')==offline(report), f'{name} HTML')
        require(report['approval']['applied'] is False, f'{name} applied')
        require(report['usage']['tool_calls']==len(trace['trace']), f'{name} read count')
        verify(report,report['recommendation'])
        for obj in report['hypotheses']+report['recommendation']['plans']:
            require(set(obj['refs'])<=report['evidence'].keys(),f'{name} missing reference')
    print(f'Checked {len(cases)} approvals, traces and offline views')


if __name__=='__main__':
    with TemporaryDirectory() as tmp:
        root = Path(tmp)/'checks'
        cases = catalog()
        generate(cases,root)
        check(root,cases)
