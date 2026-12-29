"""Local review ledger. Evidence is immutable. A decision is a record only."""
import hashlib
import json
import secrets
import sqlite3
from contextlib import closing
from datetime import datetime,timezone
from html import escape
from pathlib import Path
from tempfile import TemporaryDirectory

from advisor import advise
from drishti import SCHEMA,investigate
from intake import write_snapshot, normalize, safe_notes
from metric_contract import description, KINDS, PAYLOAD
from remediation import recommend,verify

REASONS=('Evidence reviewed','Missing evidence','Risk concern','Check alternative','Increase budget')


def now():
    return datetime.now(timezone.utc).isoformat(timespec='seconds')


def fingerprint(folder):
    h=hashlib.sha256()
    for name in sorted(SCHEMA):
        path=Path(folder)/(name+'.json')
        if path.is_symlink():
            raise PermissionError()
        if path.exists():
            if not path.is_file() or path.stat().st_size>2000000:
                raise ValueError('source size')
            h.update(name.encode()+hashlib.sha256(path.read_bytes()).digest())
    return h.hexdigest()


def package(folder,budget=50,notes=(),model=None):
    before=fingerprint(folder)
    notes=safe_notes(notes)
    d=investigate(folder,budget,model=model,notes=notes)
    if before!=fingerprint(folder):
        raise ValueError('changed source')
    # Integrity scans do not enter the evidence store or drive hypothesis selection.
    d['usage']['integrity_scans']=2
    d['usage']['integrity_bytes']=2*sum((Path(folder)/(k+'.json')).stat().st_size for k in SCHEMA if (Path(folder)/(k+'.json')).is_file())
    d['recommendation']=recommend(d)
    verify(d,d['recommendation'])
    d['advisor']=advise(d,None,notes)
    d['usage'].update(local_model_calls=d['advisor']['calls'],tokens=d['advisor']['tokens'])
    d.update(schema_version='2.1',snapshot_digest=before,created=now(),
             approval=dict(status='PENDING',applied=False,history=[]),review_state='PENDING')
    d.update(package_id=secrets.token_hex(16),version=1)
    return d


def offline(d):
    def e(x):
        return escape(str(x))
    def detail(title,obj):
        return '<details><summary>'+e(title)+'</summary><pre>'+e(json.dumps(obj,indent=2,ensure_ascii=False))+'</pre></details>'
    rec=d['recommendation']
    page="""<!doctype html><html lang="en"><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
<title>Drishti | Engineering review</title><style>body{max-width:880px;margin:4% auto;padding:24px;font:17px/1.55 system-ui;color:#19283a}
h1{font-size:34px;line-height:1.15}small{letter-spacing:.1em;color:#235679}summary{cursor:pointer;font-weight:bold}
article,details{border-top:1px solid #ccd7df;padding:14px 0}pre,body{overflow-wrap:anywhere;white-space:normal}pre{white-space:pre-wrap}
a{color:#125990}h2{font-size:22px}@media print{article{break-inside:avoid}}</style><body>"""
    page+='<small>DRISHTI / ENGINEERING REVIEW</small><h1>'+e(d['summary'])+'</h1>'
    page+='<p>'+e(d['incident_id'])+' · '+e(d['confidence'])+' confidence · '+e(d['severity'])+' severity</p>'
    if len(d['detection'])==1:
        m=d['detection'][0]
        if d['signal']['kind'] in KINDS and PAYLOAD <= m.keys():
            page+='<p>'+e(description(m))+'</p>'
        elif 'actual' in m:
            page+='<p>'+e(f"{m['asset']} delivered {m['actual']} of {m['expected']} rows. Delay {m['delay_minutes']} min against {m['sla_minutes']} min.")+'</p>'
    page+='<b>'+e(d['approval']['status'])+' · No change applied</b><p>'+e(d['rationale'])+'</p>'
    page+='<h2>'+e(rec['disposition'])+'</h2>'+e(rec['reason'])
    for gap in rec.get('missing',d['missing']):
        page+='<p>'+e(gap)+'</p>'
    for p in rec['plans']:
        page+='<article><h2>'+e(p['strategies'][0]['action'])+'</h2>'
        for k in ('asset','run','revision','preconditions','risks','impact','validation','rollback'):
            v=p[k]
            page+='<p><b>'+k.title()+'</b> '+e(' · '.join(map(str,v)) if isinstance(v,list) else v or 'Unknown')+'</p>'
        page+=' '.join('<a href="#'+e(k)+'">'+e(k)+'</a>' for k in p['refs'])
        page+='<p>'+e(p['selection_reason'])+'</p><ol>'
        for item in p['strategies']:
            page+='<li><b>'+e(item['action'])+'</b> '+e(item['reason'])+' '+e(item['condition'])
            page+=' (eligible for review)' if item['eligible'] else ' (withheld)'
            page+='</li>'
        page+='</ol>'+detail('Impact, assumptions and projections',p)+'</article>'
    for key in ('approval','hypotheses','timeline','trace','updates','usage','advisor'):
        page+=detail(key.title(),d[key])
    page+='<h2>Source records</h2>'
    for key,row in d['evidence'].items():
        page+='<div id="'+e(key)+'">'+detail(key+' / '+row['source'],row)+'</div>'
    return page+detail('Complete JSON package',d)+'</body></html>'


def receipt(key,source,body):
    # Detect drift in locally persisted packages, including a changed source pointer.
    # This is an integrity check, not authentication against a malicious DB owner.
    return hashlib.sha256(json.dumps([key,source,body]).encode()).hexdigest()


def checked(key,source,body,digest):
    if not digest or receipt(key,source,body)!=digest:
        raise ValueError('changed or pre-upgrade review')
    return json.loads(body)


class Journal:
    def __init__(self,db,cases,model=None):
        self.db,self.cases,self.model=db,cases,model
        with closing(sqlite3.connect(db)) as con,con:
            if con.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='reviews'").fetchone():
                if not con.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='receipts'").fetchone():
                    raise ValueError('Pre-upgrade journal. Choose a new --journal path.')
            con.execute('CREATE TABLE IF NOT EXISTS receipts(id TEXT PRIMARY KEY, digest TEXT NOT NULL)')
            con.execute('CREATE TABLE IF NOT EXISTS reviews(id TEXT PRIMARY KEY, source TEXT, body TEXT)')
            con.execute('CREATE TABLE IF NOT EXISTS inputs(id TEXT PRIMARY KEY, payload TEXT, notes TEXT)')
            con.execute('CREATE TABLE IF NOT EXISTS denied(at TEXT, category TEXT)')

    def deny(self):
        with closing(sqlite3.connect(self.db)) as con,con:
            con.execute('INSERT INTO denied VALUES (?,?)',(now(),'Rejected non-review request'))

    def recent(self):
        with closing(sqlite3.connect(self.db)) as con:
            rows=con.execute('SELECT r.id,r.source,r.body,c.digest FROM reviews r JOIN receipts c ON r.id=c.id ORDER BY r.rowid DESC LIMIT 24')
            result=[]
            for key,source,body,digest in rows:
                record=checked(key,source,body,digest)
                result.append(dict(id=key,incident=record['incident_id'],state=record['review_state'],version=record['version']))
            return result

    def store(self,tables,notes):
        tables,notes=normalize(tables),safe_notes(notes)
        key='import/'+secrets.token_hex(12)
        with closing(sqlite3.connect(self.db)) as con,con:
            con.execute('INSERT INTO inputs VALUES (?,?,?)',(key,json.dumps(tables),json.dumps(notes)))
        return key

    def run(self,con,key,budget,history=None):
        if key in self.cases:
            d=package(self.cases[key],budget,model=self.model)
        else:
            row=con.execute('SELECT payload,notes FROM inputs WHERE id=?',(key,)).fetchone()
            if not row:
                raise ValueError('source')
            with TemporaryDirectory() as tmp:
                write_snapshot(Path(tmp),json.loads(row[0]))
                d=package(tmp,budget,json.loads(row[1]),self.model)
        d['approval']['history']=history or []
        d.update(version=len(history or [])+1,source_key=key)
        body=json.dumps(d)
        con.execute('INSERT INTO reviews VALUES (?,?,?)',(d['package_id'],key,body))
        con.execute('INSERT INTO receipts VALUES (?,?)',(d['package_id'],receipt(d['package_id'],key,body)))
        return d

    def open(self,key,budget):
        with closing(sqlite3.connect(self.db)) as con,con:
            return self.run(con,key,budget)

    def get(self,key):
        with closing(sqlite3.connect(self.db)) as con:
            row=con.execute('SELECT source,body,digest FROM reviews JOIN receipts USING(id) WHERE id=?',(key,)).fetchone()
            if not row:
                raise ValueError('unknown review')
            return checked(key,*row)

    def decide(self,key,decision,reviewer,reason,budget=50,replacement=None):
        if decision not in ('APPROVED','REJECTED','RETURNED') or reason not in REASONS or reviewer not in ('Reviewer A','Reviewer B','Reviewer C'):
            raise ValueError('invalid decision')
        with closing(sqlite3.connect(self.db)) as con,con:
            con.execute('BEGIN IMMEDIATE')
            row=con.execute('SELECT source,body,digest FROM reviews JOIN receipts USING(id) WHERE id=?',(key,)).fetchone()
            if not row:
                raise ValueError('unknown review')
            source,body,digest=row
            d=checked(key,source,body,digest)
            original_source=source
            review=d['approval']
            if review['status']!='PENDING':
                raise ValueError('closed review')
            if replacement is not None and decision!='RETURNED':
                raise ValueError('only a new review can use revised evidence')
            if decision=='APPROVED':
                verify(d,d['recommendation'])
                if (d['status'] not in ('diagnosed','false alarm') or d['confidence']!='high'
                        or d['recommendation']['disposition'] not in ('Proposed change','No change')):
                    raise ValueError('evidence insufficient')
                if source in self.cases:
                    digest=fingerprint(self.cases[source])
                else:
                    stored=con.execute('SELECT payload FROM inputs WHERE id=?',(source,)).fetchone()
                    if not stored:
                        raise ValueError('missing input')
                    with TemporaryDirectory() as tmp:
                        write_snapshot(Path(tmp),json.loads(stored[0]))
                        digest=fingerprint(tmp)
                if d['snapshot_digest']!=digest:
                    raise ValueError('stale snapshot')
            event=dict(package_id=key,version=d['version'],decision=decision,reviewer=reviewer,reason=reason,at=now())
            review['history'].append(event)
            review['status']=d['review_state']=decision
            result=d
            if decision=='RETURNED':
                if replacement is not None:
                    tables,notes=replacement
                    tables,notes=normalize(tables),safe_notes(notes)
                    source='import/'+secrets.token_hex(12)
                    con.execute('INSERT INTO inputs VALUES (?,?,?)',(source,json.dumps(tables),json.dumps(notes)))
                result=self.run(con,source,budget,list(review['history']))
                if any(result['signal'][k]!=d['signal'][k] for k in ('asset','partition','kind')):
                    raise ValueError('different incident')
                if d['signal'].get('metric_id')!=result['signal'].get('metric_id'):
                    raise ValueError('different metric')
                if len(d['detection'])==1 and (len(result['detection'])!=1 or
                        result['detection'][0]['time']!=d['detection'][0]['time']):
                    raise ValueError('different observation')
                if len(d['detection'])==1 and any(result['detection'][0].get(k)!=d['detection'][0].get(k)
                        for k in ('actual','expected','sla_minutes','delay_minutes','critical','metric_id',
                                  'observed','unit','limit','comparison')):
                    raise ValueError('different observation')
                review['next_package']=result['package_id']
            body=json.dumps(d)
            con.execute('UPDATE reviews SET body=? WHERE id=?',(body,key))
            con.execute('UPDATE receipts SET digest=? WHERE id=?',(receipt(key,original_source,body),key))
            return result
