"""Portable, printable investigation record. The interactive app lives in studio/."""
import base64
import hashlib
import json
import re
from html import escape


_CSS = """
:root{color-scheme:dark;background:#0e1014;color:#f0f1f3;font:16px/1.6 system-ui}
body{max-width:900px;margin:5vw auto;padding:0 5vw}
h1{font-size:clamp(28px,4vw,54px);line-height:1.12;letter-spacing:-.035em}
h2{margin-top:2.5em}a,small,output{color:#adcaed}
nav,form{display:flex;gap:16px;flex-wrap:wrap;margin:1em 0}
input,button,select{font:inherit;padding:.4em .7em;max-width:100%;border-radius:.5em}
summary,button{cursor:pointer}
pre{white-space:pre-wrap;font-size:.9em;margin:1em 0}
article,details{background:#181c23;padding:1em;margin:.75em 0;border-radius:.6em}
body,pre{overflow-wrap:anywhere}article:target{outline:2px solid #adcaed}
@media print{:root{background:white;color:black}nav,form{display:none}article,details{background:white}a,small{color:black}}
"""
_JS = """
for (const panel of document.querySelectorAll('#evidence')) {
  const input=panel.querySelector('input'),select=panel.querySelector('select')
  if (!input || !select) continue
  const items=panel.querySelectorAll('article'), output=panel.querySelector('output')
  function filter(){
    let count=0
    for(const row of items){
      row.hidden=!!((select.value && row.dataset.group!==select.value) ||
        !row.textContent.toLowerCase().includes(input.value.trim().toLowerCase()))
      if(!row.hidden) count++
    }
    output.textContent=count+' of '+items.length
  }
  function reset(){input.value=select.value='';filter()}
  function follow(){
    if(!/^#E[0-9]+$/.test(location.hash))return
    const record=document.getElementById(location.hash.slice(1))
    if(record){reset();record.focus();record.scrollIntoView()}
  }
  input.addEventListener('input',filter)
  select.addEventListener('change',filter)
  panel.querySelector('button').addEventListener('click',reset)
  window.addEventListener('hashchange',follow)
  filter()
  follow()
}
"""


def digest(text):
    return base64.b64encode(hashlib.sha256(text.encode()).digest()).decode()


def block(value):
    return '<pre>'+escape(json.dumps(value, indent=2, ensure_ascii=False))+'</pre>'


def render(report):
    evidence = report['evidence']
    if any(not re.fullmatch(r'E[0-9]+', key) for key in evidence):
        raise ValueError('Invalid evidence ID')

    def links(refs):
        return ' '.join(f'<a href="#{key}">{key}</a>' for key in refs if key in evidence)

    policy = (f"default-src 'none'; style-src 'sha256-{digest(_CSS)}'; "
              f"script-src 'sha256-{digest(_JS)}'; base-uri 'none'; form-action 'none'")
    sections = ['<!doctype html><html lang="en"><meta charset="utf-8">',
                f'<meta http-equiv="Content-Security-Policy" content="{policy}">',
                '<meta name="viewport" content="width=device-width,initial-scale=1">',
                f'<title>Drishti | Investigation record</title><style>{_CSS}</style><body>',
                '<small>DRISHTI &nbsp; / &nbsp; INVESTIGATION RECORD</small>',
                '<h1>'+escape(report['summary'])+'</h1>',
                '<p>'+escape(' · '.join(str(report.get(k,'')) for k in ('status','severity','confidence')))+' confidence</p>',
                '<nav><a href="#hypotheses">Hypotheses</a><a href="#trace">Trace</a><a href="#evidence">Evidence</a></nav>']
    for name in ('rationale','missing','detection','hypotheses','timeline','updates','trace','usage'):
        value = report.get(name)
        sections.append(f'<h2 id="{name}">{name.title()}</h2>')
        if not value:
            sections.append('<p>None recorded.</p>')
        for item in value if isinstance(value,list) else [value]:
            if isinstance(item,dict):
                label = next((item[k] for k in ('mechanism','reason','time','asset') if item.get(k)),name.title())
                sections.append('<details><summary>'+escape(str(label))+'</summary>'+links(item.get('refs',[]))+block(item)+'</details>')
            elif item:
                sections.append('<p>'+escape(str(item))+'</p>')
    sources = sorted({str(v.get('source','unknown')) for v in evidence.values()})
    options = ''.join('<option>'+escape(v)+'</option>' for v in sources)
    sections.append('<section id="evidence"><h2>Evidence</h2><form><input type="search" aria-label="Search evidence" placeholder="Search evidence"><select aria-label="Source"><option value="">All sources</option>'+options+'</select><button type="button">Reset</button><output></output></form>')
    for key,record in evidence.items():
        source = escape(str(record.get('source','unknown')))
        sections.append(f'<article id="{key}" tabindex="-1" data-group="{source}"><strong>{key} · {source}</strong>'+block(record)+'</article>')
    sections.append(f'</section><script>{_JS}</script></body></html>')
    return ''.join(sections)

