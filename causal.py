"""Evidence checks for scoped symptom attribution."""
from collections import defaultdict
from datetime import datetime
from metric_contract import DELIVERY, breached

def unique_keys(pairs):
    result=dict(pairs)
    if len(result)!=len(pairs):
        raise ValueError('Duplicate key in telemetry')
    return result

def symptoms(metric):
    result=set()
    if breached(metric): result.add('metric')
    if not DELIVERY <= metric.keys(): return result
    if metric['actual']!=metric['expected']: result.add('volume')
    if metric['delay_minutes']>metric['sla_minutes']: result.add('freshness')
    return result

def eligible_edges(links,bindings,impact,missing):
    """Enforce actual consumption where available. Ignore discarded retries."""
    result=[]
    observations=defaultdict(set)
    for e in links:
        a,b=e['src'],e['dst']
        if a not in bindings or b not in bindings: continue
        source,consumer=bindings[a],bindings[b]
        if 'src_run' in e:
            if e['dst_run']!=consumer[3]: continue
            observations[a,b].add((e['src_run'],e['input_rows'],e['expected_rows'],e['consumed_at'],e.get('due_at')))
            if (e['src_run']!=source[3] or not source[0]<=e['consumed_at']<=consumer[1]
                    or a not in impact or e['input_rows']!=impact[a]['actual']
                    or e['expected_rows']!=impact[a]['expected']):
                if a in impact: missing.append('Transfer inconsistent with selected output '+a+' to '+b)
                continue
        elif source[0]>consumer[1]: continue
        result.append(e)
    for (a,b),rows in observations.items():
        if len(rows)>1: missing.append('Conflicting consumed outputs '+a+' to '+b)
    return [e for e in result if len(observations[e['src'],e['dst']])<=1]

def explain(run,code,fields,effects,requested,chain,impact,observations,strict,path=()):
    """Return supported symptom set, evidence tier and reason for withholding."""
    local=impact[run['asset']]
    common=set(requested)
    for asset in chain: common &= symptoms(impact[asset])
    if run['status']!='failed' and not strict:
        return [],'unresolved','Check whether the observed fault affected publication'
    if not strict:
        if code=='F9':
            return [],'unresolved','Need evidence that the exception blocked publication'
        if 'volume' in common and all(impact[a]['actual']<impact[a]['expected'] for a in chain):
            return ['volume'],'conditional',''
        return [],'unresolved','Need a measured effect matching the reported symptom'
    events=[e for e in effects if e['field'] in fields]
    if 'metric' in common:
        # Volume and timing transfers cannot establish value or latency propagation.
        if len(chain)!=1 or len(events)!=1:
            return [],'unresolved','Need one measured local effect matching the alert'
        effect=events[0]
        if (effect['event']=='metric' and max(observations)<=effect['time']<=run['time']<=local['time']
                and all(effect[k]==local[k] for k in ('metric_id','unit','observed'))):
            return ['metric'],'measured',''
        return [],'unresolved','Check the effect field, metric, units, value and time'
    events=[e for e in events if e['event']!='metric']
    signatures={(e['event'],e['field'],e['time'],e['lost_rows'],e['delay_minutes']) for e in events}
    if len(signatures)!=1:
        return [],'unresolved','Need one consistent publication effect for this mechanism'
    e=events[0]
    if not max(observations)<=e['time']<=local['time']:
        return [],'unresolved','Effect timing is inconsistent with the measurement or publication'
    if path and 'consumed_at' in path[0] and e['time'] > path[0]['consumed_at']:
        return [],'unresolved','Publication effect occurred after downstream consumption'
    if path and 'consumed_at' in path[0] and e['time'] > run['time']:
        return [],'unresolved','Effect postdates completion of the producing attempt'
    supported=[]
    if ('volume' in common and e['event'] in ('quarantine','blocked','rejected')
            and e['lost_rows']==local['expected']-local['actual']>0
            and all(impact[a]['actual']<impact[a]['expected'] for a in chain)):
        supported.append('volume')
    required_lag=max(impact[a]['delay_minutes']-impact[a]['sla_minutes'] for a in chain)
    def lag(edge):
        fmt='%Y-%m-%dT%H:%M:%SZ'
        return (datetime.strptime(edge['consumed_at'],fmt)-datetime.strptime(edge['due_at'],fmt)).total_seconds()/60
    if ('freshness' in common and all('due_at' in edge and lag(edge)>=required_lag for edge in path) and e['event'] in ('delay','blocked')
            and all(impact[a]['delay_minutes'] >= e['delay_minutes'] for a in chain) and e['delay_minutes']>0
            and all(e['delay_minutes']>=impact[a]['delay_minutes']-impact[a]['sla_minutes'] for a in chain)):
        supported.append('freshness')
    return (supported,'measured','') if supported else ([], 'unresolved','Effect cannot account for the requested breach')
