"""Optional local Ollama hypothesis selector. Never forwards free text or identifiers."""
import http.client
import json
import re
from drishti import RULES, LOCATION

PROMPT = ('Select up to three competing hypotheses to test. Return JSON {"rules":["F3"]} '
          'using only available rule IDs. Return an empty list if none fit. These are leads only. ')
SETTINGS = {'temperature':0,'seed':41,'num_predict':96}


def advise(d, model=None, notes=()):
    observed={r['field'] for r in d['evidence'].values() if r.get('field') in LOCATION}
    candidates={code:rule[0] for code,rule in RULES.items()
                if any(field in observed for field in rule[1:2]+rule[3:4])}
    result=dict(mode='symbolic',context_leads=list(notes),suggestions=[],calls=0,tokens=0)
    if not model:
        return result
    if not re.fullmatch(r'[a-zA-Z0-9_.:/-]{1,90}',model):
        raise ValueError('model')
    context=dict(fields=sorted(observed),rules=candidates,symptoms=d['requested_symptoms'],
                 context_types=[i for i,v in enumerate(('Join','Filter','Time conversion','Retry','Type conversion','Access','Schema'))
                                if any(n.startswith(v) for n in notes)])
    prompt=PROMPT+json.dumps(context,sort_keys=True)
    result.update(mode='local inference unavailable; symbolic fallback',model=model,
                  prompt=prompt,options=SETTINGS,calls=1,tokens=None)
    conn=http.client.HTTPConnection('127.0.0.1',11434,timeout=8)
    try:
        body=dict(model=model,prompt=prompt,stream=False,format='json',options=SETTINGS)
        conn.request('POST','/api/generate',json.dumps(body),{'Content-Type':'application/json'})
        response=conn.getresponse()
        if response.status!=200:
            return result
        output=json.loads(response.read(65536))
        counts=[output['prompt_eval_count'],output['eval_count']]
        if all(type(n)==int and n>=0 for n in counts):
            result.update(input_tokens=counts[0],output_tokens=counts[1],tokens=sum(counts))
        selected=json.loads(output['response'])['rules']
        if not isinstance(selected,list) or len(selected)>3 or any(k not in candidates for k in selected):
            return result
        leads=[]
        for rule in dict.fromkeys(selected):
            matches=[h for h in d['hypotheses'] if h.get('rule')==rule]
            leads.append(dict(rule=rule,hypothesis=candidates[rule],
                              checks=[dict(asset=h['asset'],run=h['run'],verdict=h['verdict'],refs=h['refs']) for h in matches],
                              status='Compared with retrieved evidence' if matches else 'Unverified'))
        result.update(mode='local advisory only',suggestions=leads)
    except (OSError,http.client.HTTPException,KeyError,ValueError,TypeError,RecursionError):
        pass
    finally:
        conn.close()
    return result
