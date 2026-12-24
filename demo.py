"""Live, temporary investigation session. Nothing is sent or retained."""
import json
import shutil
import tempfile
import webbrowser
from pathlib import Path
from drishti import investigate, export

def session(root, launch=True):
    snapshot=root/'snapshot'
    shutil.copytree(Path(__file__).parent/'samples'/'12',snapshot)
    original=json.loads((snapshot/'manifests.json').read_text())
    target=next(row for row in original if row['asset']=='transform')
    for choice in (None,'t1','t2','unseen'):
        rows=[row for row in original if row!=target]
        if choice: rows.append(dict(target,run=choice))
        (snapshot/'manifests.json').write_text(json.dumps(rows))
        d=investigate(snapshot)
        print('Producer',choice or 'unknown','|',d['status'],'|',d['summary'],'|',len(d['trace']),'reads')
        if launch:
            out=root/(choice or 'unknown')
            export(d,snapshot,out)
            page=(out/'index.html').as_uri()
            print(page)
            webbrowser.open(page)
            input('Press Enter to continue. ')

def sql_session(root, launch=True):
    from pipeline import execute
    for scenario in ('healthy','fanout','recovered','retry_failure','schema','duplicate'):
        folder=root/scenario
        folder.mkdir()
        for key,value in execute(scenario).items():
            (folder/(key+'.json')).write_text(json.dumps(value),encoding='utf8')
        report=investigate(folder,budget=12)
        print(scenario,report['status'],report['summary'],len(report['trace']),'reads')
        if launch:
            out=root/(scenario+'-review')
            export(report,folder,out)
            page=(out/'index.html').as_uri()
            print(page)
            webbrowser.open(page)
            input('Press Enter for the next execution. ')

if __name__=='__main__':
    import sys
    with tempfile.TemporaryDirectory() as tmp:
        run=sql_session if '--sqlite' in sys.argv else session
        run(Path(tmp),'--console' not in sys.argv)
