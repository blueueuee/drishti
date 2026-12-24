"""Self-contained incident review. Only the fixed, hash-approved script can run."""
import base64
import hashlib
from html import escape
import re

_CSS = """
*{box-sizing:border-box}body{margin:0 auto;padding:20px;width:min(1160px,100%);background:#f2f5f6;color:#163247;font:16px/1.5 system-ui,sans-serif;overflow-wrap:anywhere}
header,nav,.row{display:flex;align-items:center;flex-wrap:wrap;gap:10px 20px}
header{justify-content:space-between;margin-bottom:16px;color:#096b60;font-size:14px}
header strong{letter-spacing:3px}main{background:#102f42;color:#f9fcff;padding:clamp(16px,3vw,35px);border-radius:14px}
h1{font-size:clamp(23px,3vw,35px);line-height:1.18;max-width:42ch;margin:12px 0 24px;letter-spacing:-.02em}
.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:12px;border-top:1px solid #486171;padding-top:16px}
.stats b{font-size:19px}small{display:block;color:#a7e5db;letter-spacing:1px;text-transform:uppercase;font-size:12px}
nav{padding:14px 2px}a{color:#00675c;text-underline-offset:3px;font-weight:600}
nav a{text-decoration:none}a:hover{text-decoration:underline}section{margin-bottom:16px;border:1px solid #d7e1e6;background:white;border-radius:12px;padding:clamp(14px,2vw,24px)}
h2,h3,p{margin:0 0 10px}h2{font-size:21px}h3{font-size:17px}section p:last-child{margin-bottom:0}
article,details{border-top:1px solid #e0e7ec;padding:12px 0}article details{border:0;padding:5px 0 0}
summary{cursor:pointer;color:#17475c;font-weight:600}summary:hover{color:#007061}
dl{display:grid;grid-template-columns:minmax(80px,23%) minmax(0,1fr);gap:5px 10px;margin:.5rem 0}
dt,.muted,output{color:#506879}dd{margin:0}dl dl{margin:0}.item+.item{border-top:1px dotted #b9c8ce}
.warn{border-left:5px solid #ba690d;background:#fffbef}.badge,.ref{display:inline-block;padding:2px 7px;background:#edf2f6;border-radius:5px;font-size:14px;font-weight:650}
.supported,.ref{background:#e3f4ef;color:#096050}.unresolved{background:#fff0cf;color:#804000}.ref{text-decoration:none;margin:2px 1px}
:target{outline:3px solid #008879;outline-offset:3px}article:target{background:#f0faf7}article,section{scroll-margin:12px}
.filters{margin-bottom:12px;display:none}.enhanced .filters{display:flex}
input,select,button{border:1px solid #afbfc8;border-radius:6px;background:white;color:#163247;padding:7px 10px;font:inherit;max-width:100%}
button{cursor:pointer}button:hover{background:#e3f4ef}time{font:14px ui-monospace,monospace}
[hidden]{display:none!important}ul{padding-left:22px}li+li{margin-top:6px}
@media(max-width:570px){body{padding:10px}.row{gap:6px 10px}dl dl{display:block}.stats{grid-template-columns:1fr 1fr}}
@media print{.enhanced .filters,nav{display:none}main{background:white;color:black;padding:0}small{color:black}article{break-inside:avoid}}
"""

_JS = """
'use strict';
const launch = document.querySelector?.('#run');
if (launch) launch.addEventListener('click', () => {
  const budget = document.querySelector('#budget');
  if (!budget.reportValidity()) return;
  location.search = new URLSearchParams({case:document.querySelector('#case').value,budget:budget.value});
});
const groups = new Map();
for (const section of document.querySelectorAll('section[data-search]')) {
  const input = section.querySelector('input');
  const select = section.querySelector('select');
  if (!input || !select) continue;
  const rows = Array.from(section.querySelectorAll('article'));
  const output = section.querySelector('output');
  const index = rows.map(row => row.textContent.toLowerCase());
  function filter() {
    const term = input.value.trim().toLowerCase();
    let shown = 0;
    rows.forEach((row,i) => {
      row.hidden = (select.value !== '' && row.dataset.group !== select.value) || !index[i].includes(term);
      if (!row.hidden) shown++;
    });
    output.textContent = shown + ' of ' + rows.length;
  }
  function reset() {
    input.value = select.value = '';
    filter();
  }
  groups.set(section.id, reset);
  input.addEventListener('input',filter);
  select.addEventListener('change',filter);
  section.querySelector('button').addEventListener('click',reset);
  filter();
}
document.documentElement.classList.add('enhanced');
function reveal(hash) {
  if (!/^#E[0-9]+$/.test(hash)) return;
  const row = document.getElementById(hash.slice(1));
  if (!row) return;
  if (row.hidden) groups.get('evidence')();
  row.scrollIntoView({block:'start'});
  row.focus({preventScroll:true});
}
window.addEventListener('hashchange',() => reveal(location.hash));
document.addEventListener('click',event => {
  const link = event.target.closest('a.ref');
  if (link) reveal(link.hash);
});
reveal(location.hash);
"""


def _digest(text):
    return base64.b64encode(hashlib.sha256(text.encode()).digest()).decode()


def text(value):
    return escape(str(value), quote=True)


def render(d):
    evidence = d['evidence']
    if any(not re.fullmatch(r'E[0-9]+', ref) for ref in evidence):
        raise ValueError('Invalid evidence identifier')

    def show(value):
        if isinstance(value, dict) and value:
            return '<dl>' + ''.join(
                f'<dt>{text(k.replace("_"," "))}</dt><dd>{show(v)}</dd>'
                for k, v in value.items()) + '</dl>'
        if isinstance(value, list) and value:
            if all(isinstance(x, str) for x in value):
                return ' '.join(map(show, value))
            return ''.join(f'<div class="item">{show(x)}</div>' for x in value)
        if value is None or value in ([], {}):
            return '—'
        if isinstance(value, str) and value in evidence:
            return f'<a class="ref" href="#{value}">{value}</a>'
        return text(value)

    def fold(title, value):
        return f'<details><summary>{text(title)}</summary>{show(value)}</details>'

    def panel(key, title, records, group_key, label, format_row):
        parts = [f'<section id="{key}" data-search><h2>{title}</h2>']
        if not records:
            return parts[0] + '<p>None recorded.</p></section>'
        options = sorted({str(row.get(group_key, '')) for row in records} - {''})
        parts.append(f'<div class="row filters"><input type="search" aria-label="Search {title}" placeholder="Search {title.lower()}">'
                     f'<select aria-label="Filter {title} by {label}"><option value="">All {label}</option>')
        parts.extend(f'<option value="{text(k)}">{text(k)}</option>' for k in options)
        parts.append('</select><button type="button">Clear</button><output aria-live="polite"></output></div>')
        for i, row in enumerate(records, 1):
            anchor = f' id="{row["id"]}" tabindex="-1"' if key == 'evidence' else ''
            parts.append(f'<article{anchor} data-group="{text(row.get(group_key,""))}">{format_row(row,i)}</article>')
        return ''.join(parts) + '</section>'

    def hypothesis(row, _):
        verdict = row['verdict']
        css = verdict if verdict in ('supported', 'unresolved') else ''
        chain = ' → '.join(text(node) for node in row.get('path', []))
        return (f'<h3><span class="badge {css}">{text(verdict)}</span> {text(row["mechanism"])}</h3>'
                f'<p>{text(row["asset"])} / {text(row["run"])} &nbsp; {chain}</p>'
                + '<p>'+text(row.get('basis','unresolved'))+' · '+text(', '.join(row.get('explained',[])) or 'No symptom attributed')+'</p>'
                + show(row['refs']) + fold('Inspect checks', row))

    def event(row, _):
        obs = evidence.get(row['ref'], {})
        description = ' · '.join(text(obs[k]) for k in ('run','status','field','value') if k in obs)
        return (f'<div class="row"><time>{text(row["time"])}</time><b>{text(row["asset"])}</b>'
                f'<span>{text(row["source"])}</span><span>{description}</span>{show(row["ref"])}</div>')

    def step(row, i):
        return (f'<div class="row"><b>{i}. {text(row["tool"])}</b><span>{text(row.get("reason",""))}</span>'
                f'<span class="badge">{text(row["status"])}</span></div>'
                + show(row.get('refs')) + fold('Read details', row))

    def record(row, _):
        return (f'<div class="row"><b>{row["id"]}</b><span>{text(row["source"])}.json · row {text(row["row"])}</span>'
                '<a href="#top">Overview ↑</a></div>' + show({k:v for k,v in row.items() if k != 'id'}))

    csp = (f"default-src 'none'; script-src 'sha256-{_digest(_JS)}'; style-src 'sha256-{_digest(_CSS)}'; "
           "base-uri 'none'; form-action 'none'; object-src 'none'")
    parts = ['<!doctype html><html lang="en"><head><meta charset="utf-8">',
             '<meta name="viewport" content="width=device-width,initial-scale=1">',
             f'<meta http-equiv="Content-Security-Policy" content="{csp}">',
             f'<title>Drishti | Incident review</title><style>{_CSS}</style></head><body id="top">',
             '<header><strong>DRISHTI</strong>Read-only incident review</header>',
             f'<main>{text(d["incident_id"])}<h1>{text(d["summary"])}</h1><div class="stats">']
    stats = {k:d[k] for k in ('status','severity','confidence','classification')}
    stats['Tool reads'] = d['usage']['tool_calls']
    parts.extend(f'<div><small>{k}</small><b>{text(v)}</b></div>' for k,v in stats.items())
    parts.append('</div></main><nav aria-label="Report sections"><a href="#impact">Impact</a>'
                 '<a href="#hypotheses">Hypotheses</a><a href="#timeline">Timeline</a>'
                 '<a href="#trace">Investigation</a><a href="#evidence">Evidence</a></nav>')
    if d['missing']:
        parts.append('<section class="warn"><h2>Evidence gaps</h2><ul>'
                     + ''.join(f'<li>{text(m)}</li>' for m in d['missing']) + '</ul></section>')
    parts.append(f'<section id="impact"><h2>Impact on {text(d["signal"]["asset"])}</h2>')
    for m in d['detection']:
        parts.append(f'<p><b>{text(m["actual"])} of {text(m["expected"])} rows</b> · '
                     f'{text(m["delay_minutes"])} min delay against a {text(m["sla_minutes"])} min limit {show(m["ref"])}</p>')
    parts.append(f'<p>Affected assets &nbsp; {show(d["impact"])}</p><p class="muted">{text(d["rationale"])}</p>')
    parts.append(fold('Signal and detection', [d['signal'], *d['detection']]))
    parts.append(fold('Dependency transfers', d['dependencies']))
    parts.append(fold('Resource usage', d['usage']))
    covered = set(stats) | {'incident_id','summary','missing','impact','rationale','signal','detection',
                            'dependencies','usage','hypotheses','timeline','trace','evidence','updates'}
    parts.append(fold('Additional diagnostic fields', {k:v for k,v in d.items() if k not in covered}) + '</section>')
    parts.append(panel('hypotheses','Hypotheses',d['hypotheses'],'verdict','verdicts',hypothesis))
    parts.append('<section>' + fold('Attempt selection and candidate history',d['updates']) + '</section>')
    parts.append(panel('timeline','Timeline',d['timeline'],'asset','assets',event))
    parts.append(panel('trace','Investigation trace',d['trace'],'tool','tools',step))
    parts.append(panel('evidence','Evidence',[dict(v,id=k) for k,v in evidence.items()],'source','sources',record))
    return ''.join(parts) + f'<script>{_JS}</script></body></html>'
