"""Drishti Level 2. Offline symbolic investigation over typed snapshots."""
import argparse
from privacy import mask_record, check_aliases, suspicious
from metric_contract import KINDS, DELIVERY, PAYLOAD, normalize_measure, matches, breached
from causal import unique_keys, symptoms, eligible_edges, explain
import json
import re
import sys
import time
import tracemalloc
from collections import deque, defaultdict
from datetime import datetime
from pathlib import Path
from operator import gt, eq
from planner import COST, choose, schedule, producer_options, valid_paths

# label, measurement, operator, threshold or field, optional corroboration
RULES = {
 'F1': ('Pipeline timed out', 'duration', gt, 'timeout', None),
 'F2': ('Required columns missing', 'required_columns', gt, 'matched_columns', None),
 'F3': ('Join multiplied rows under a uniqueness contract', 'join_rows', gt, 'input_rows', ('unique_required',1)),
 'F4': ('Service errors during degraded health', 'service_errors', gt, 0, ('health_ok',0)),
 'F5': ('Access denied with expired credentials', 'denied', gt, 0, ('expired',1)),
 'F6': ('Memory limit exceeded', 'memory_peak', gt, 'memory_limit', None),
 'F7': ('API rate limit with retries exhausted', 'http_status', eq, 429, ('retries_left',0)),
 'F8': ('Null count exceeded data contract', 'nulls', gt, 'allowed_nulls', None),
 'F9': ('Application exception after revision change', 'exceptions', gt, 0, ('version_changed',1)),
}
RULES.update({
 'F1b': ('Scheduler queue wait exceeded its deadline','queue_seconds',gt,'queue_limit',None),
 'F2b': ('Incompatible column types under strict validation','type_errors',gt,0,('strict_types',1)),
 'F3b': ('Transform lost rows under a preservation contract','rows_before',gt,'rows_after',('preserve_rows',1)),
 'F4b': ('Cloud quota exhausted with rejected requests','quota_rejections',gt,0,('quota_remaining',0)),
 'F5b': ('Access denied by policy','denied',gt,0,('policy_denied',1)),
 'F6b': ('Disk allocation exceeded available capacity','disk_requested',gt,'disk_free',None),
 'F7b': ('Upstream gateway timeout after retries','http_status',eq,504,('retries_left',0)),
 'F8b': ('Duplicate keys exceeded data contract','duplicates',gt,'allowed_duplicates',None),
 'F8c': ('Quality indicator exceeded declared ceiling','quality_value',gt,'quality_limit',None),
 'F9b': ('Application dependency below required major version','min_major',gt,'loaded_major',('import_failed',1)),
})
FIELDS={'logs':'queue_seconds quota_rejections disk_requested loaded_major import_failed duration service_errors denied memory_peak http_status exceptions',
        'profiles':'quality_value type_errors rows_before rows_after duplicates matched_columns join_rows input_rows health_ok nulls',
        'changes':'quality_limit queue_limit strict_types preserve_rows quota_remaining policy_denied disk_free allowed_duplicates min_major timeout required_columns unique_required expired memory_limit retries_left allowed_nulls version_changed'}
LOCATION={f:s for s,fs in FIELDS.items() for f in fs.split()}
SCHEMA={'signal':'asset partition','edges':'src dst affected',
        'metrics':'asset partition time actual expected sla_minutes delay_minutes critical',
        'runs':'asset partition time run status version','manifests':'asset partition time run',
        'effects':'asset partition run time event field lost_rows delay_minutes',
        'history':'asset time code','code':'asset partition run time version revision',
        **{s:'asset partition time run field value' for s in FIELDS}}

def identifier(v):
    if (type(v)!=str or not re.fullmatch(r'[A-Za-z0-9_.:+-]{1,64}',v)
        or re.search(r'secret|bearer|password|token|AKIA|sk-|ghp_|github_pat_|AIza|xox[baprs]-|private.key|[0-9]{10}|(?:\d[.-]?){10}',v,re.I)):
        raise ValueError('Use pseudonymous identifiers')
    return v

def sanitize(source,row):
    clean={}
    keys=SCHEMA[source]
    if source=='metrics' and PAYLOAD.intersection(row):
        normalize_measure(row,clean,identifier)
        if not DELIVERY.intersection(row):
            keys='asset partition time critical'
    if source=='effects' and row.get('event')=='metric':
        keys='asset partition run time event field'
        normalize_measure(row,clean,identifier,effect=True)
    if source=='edges' and any(k in row for k in ('src_run','dst_run','consumed_at','input_rows','expected_rows')):
        keys='src dst src_run dst_run consumed_at input_rows expected_rows'
        if 'due_at' in row:
            keys+=' due_at'
    for k in keys.split():
        v=row[k]
        if k in ('critical','affected'):
            if type(v)!=bool: raise ValueError(k)
        elif k=='value' and v is None and row.get('field')=='unmapped':
            pass
        elif k in ('actual','expected','sla_minutes','delay_minutes','value','input_rows','expected_rows','lost_rows'):
            if type(v) not in (int,float) or not 0<=v<1e25: raise ValueError(k)
        elif k in ('time','consumed_at','due_at'):
            fmt='%Y-%m-%dT%H:%M:%SZ'
            if datetime.strptime(v,fmt).strftime(fmt)!=v: raise ValueError(k)
        elif k=='field' and v not in LOCATION:
            v='unmapped'
        else:
            identifier(v)
        clean[k]=v
    if source=='code' and 'file_id' in row:
        for k in ('repository_id','file_id'):
            clean[k]=identifier(row[k])
        if row.get('inspection') not in ('changed','unchanged','present'):
            raise ValueError('inspection')
        clean['inspection']=row['inspection']
        if row.get('structure') not in ('join','filter','cast','config','other'):
            raise ValueError('structure')
        clean['structure']=row['structure']
    if 'binding' in row:
        if (row.get('origin') not in ('sql_history','git','monitoring','config','logs','pipeline','airflow','cloud','dbt')
                or type(row['binding'])!=int or not 1<=row['binding']<=5000):
            raise ValueError('source binding')
        clean.update(origin=row['origin'],binding=row['binding'])
        if 'origin_row' in row:
            if type(row['origin_row'])!=int or not 1<=row['origin_row']<=5000:
                raise ValueError('source row')
            clean['origin_row']=row['origin_row']
    if source=='signal':
        kind=row.get('kind',row.get('type','unspecified'))
        if type(kind) is not str or ('type' in row and row['type'] != kind):
            raise ValueError('Invalid or conflicting signal kind and type')
        if row.get("inspect_code") is True:
            clean["inspect_code"]=True
        if 'require_effects' in row:
            if type(row['require_effects'])!=bool: raise ValueError('require_effects')
            clean['require_effects']=row['require_effects']
        clean['kind']=kind if kind in ('volume','freshness','volume_or_freshness','unspecified') else 'unknown'
        if kind not in KINDS and clean['kind']=='unknown' and 'metric_id' in row:
            # A caller may introduce a new dimension with an explicit quantitative contract.
            kind='metric'
        if kind in KINDS:
            clean['kind']=kind
            if 'metric_id' in row:
                clean['metric_id']=identifier(row['metric_id'])
            elif kind!='metric':
                clean['metric_id']=kind
        alerts=row.get('alerts',[])
        if type(alerts)!=list or len(alerts)>500: raise ValueError('alerts')
        clean.update(alerts=[identifier(a) for a in alerts],text='Free text withheld')
    if source=='edges' and 'input_rows' in clean:
        clean['affected']=(clean['input_rows']!=clean['expected_rows'] or
                           ('due_at' in clean and clean['consumed_at']>clean['due_at']))
        if 'affected' in row and row['affected'] is not clean['affected']: raise ValueError('Conflicting transfer')
    if source=='effects' and clean['event'] not in ('delay','blocked','rejected','quarantine','metric'): raise ValueError('event')
    if source=='runs' and clean['status'] not in ('ok','failed'): raise ValueError('status')
    if row.get('security_flag') is True or suspicious(row):
        clean['security_flag']=True
    return mask_record(source,clean)

class Reader:
    def __init__(self,folder,budget):
        self.root=Path(folder).resolve(strict=True)
        self.budget=budget
        self.trace,self.evidence,self.cache,self.missing=[],{},{},[]
        self.cutoff=None
        self.aliases={}
        self.deadline=time.monotonic()+60

    def read(self,source,reason,**scope):
        if source not in SCHEMA:
            self.trace.append(dict(status='denied',tool='unauthorized operation',refs=[]))
            raise PermissionError()
        key=(source,tuple(sorted(scope.items())))
        if key in self.cache: return self.cache[key]
        if len(self.trace)>=self.budget or time.monotonic()>self.deadline:
            self.missing.append('Investigation budget exhausted')
            return []
        path=self.root/(source+'.json')
        event=dict(tool=source,filters=scope,reason=reason,refs=[])
        self.trace.append(event)
        result=[]
        self.cache[key]=result
        if path.is_symlink(): raise PermissionError()
        if not path.is_file():
            event['status']='unavailable'
            if source not in ('history','code'): self.missing.append('Unavailable source '+source)
            return []
        if path.stat().st_size>2000000: raise ValueError('size')
        payload=path.read_bytes()
        event['bytes_read']=len(payload)
        rows=json.loads(payload.decode('utf8'),object_pairs_hook=unique_keys)
        if source=='signal': rows=[rows]
        if type(rows)!=list or len(rows)>5000: raise ValueError('array')
        for i,row in enumerate(rows,1):
            if type(row)!=dict: raise ValueError('row')
            clean=sanitize(source,row)
            check_aliases(self.aliases,row,clean)
            if any(clean.get(k)!=v for k,v in scope.items()): continue
            if self.cutoff and clean.get('time','')>self.cutoff:
                self.missing.append('Excluded later '+source+' evidence')
                continue
            if clean.get('security_flag'):
                event['security']='Suspicious content detected. Free text discarded.'
            ref='E'+str(len(self.evidence)+1)
            self.evidence[ref]=dict(source=source,row=i,**clean)
            result.append(dict(ref=ref,**clean))
            event['refs'].append(ref)
        event['status']='retrieved' if result else 'empty'
        return result

def traverse(target,edges,reverse):
    graph=defaultdict(list)
    for e in edges:
        a,b=e['src'],e['dst']
        if reverse: a,b=b,a
        graph[a].append((b,e))
    paths={target:[]}
    queue=deque([target])
    while queue:
        a=queue.popleft()
        for b,e in graph[a]:
            if b not in paths:
                paths[b]=[e]+paths[a] if reverse else paths[a]+[e]
                queue.append(b)
    return paths

def carries(edge,symptom):
    if 'src_run' not in edge:
        return symptom=='volume' and edge['affected']
    if symptom=='volume':
        return edge['input_rows'] < edge['expected_rows']
    return 'due_at' in edge and edge['consumed_at']>edge['due_at']


DOMAINS=dict(zip(RULES,('Orchestration','Schema','Transformation','Cloud service',
    'Access','Infrastructure','External API','Data quality','Application')))


def diagnose(r,mode,costs,model=None,notes=()):
    if mode not in ('adaptive','latest','fixed','single','eager'): raise ValueError('mode')
    read,missing=r.read,r.missing
    signal=read('signal','Identify reported asset and partition')[0]
    target,p=signal['asset'],signal['partition']
    kind=signal['kind']
    numeric=kind in KINDS
    metrics=read('metrics','Compare the alert with its declared contract',partition=p)
    seen=[m for m in metrics if m['asset']==target]
    if len(seen)!=1: missing.append('Need one unambiguous target metric')
    elif numeric and not matches(signal,seen[0]):
        missing.append('Supply matching metric_id, unit, observed, comparison and limit for '+kind)
    elif not numeric and not DELIVERY <= seen[0].keys():
        missing.append('Supply row counts and delivery time for this alert')
    else: r.cutoff=seen[0]['time']
    links=read('edges','Map upstream causes and downstream exposure')
    transfers=defaultdict(set)
    for e in links: transfers[e['src'],e['dst']].add(e['affected'])
    for (a,b),values in transfers.items():
        if len(values)>1 and not any('src_run' in edge for edge in links): missing.append('Conflicting transfer evidence '+a+' to '+b)
    paths=traverse(target,links,True)
    downstream=set(traverse(target,links,False))-{target}
    observed=defaultdict(list)
    for m in metrics:
        if r.cutoff and m['time']<=r.cutoff and (m['asset'] in paths or m['asset'] in downstream):
            observed[m['asset']].append(m)
    impact={}
    for a,ms in observed.items():
        if numeric and a!=target: continue
        if len(ms)>1:
            missing.append('Conflicting metrics for '+a)
            continue
        m=ms[0]
        if numeric:
            if a==target and breached(m): impact[a]=m
        elif symptoms(m) & {'volume','freshness'}:
            impact[a]=m
    routes=valid_paths(target,links,transfers,impact)
    requested=symptoms(seen[0]) if r.cutoff else set()
    requested &= {'metric'} if numeric else {'volume','freshness'}
    if kind in ('volume','freshness'): requested &= {kind}
    if kind=='unknown':
        requested.clear()
        missing.append('No measurement contract for this alert kind')
    if kind=='unspecified' and not requested:
        missing.append('Confirm signal.kind with the sender before clearance. For delivery alerts '
                       'use volume, freshness or volume_or_freshness. Alert labels alone are insufficient.')
    active=bool(requested)
    strict=numeric or signal.get('require_effects',False) or (r.root/'effects.json').is_symlink() or (r.root/'effects.json').exists() or any('src_run' in e for e in links)
    if any('src_run' in e for e in links) and any('src_run' not in e for e in links):
        raise ValueError('Mixed transfer formats')
    losses=[max(0,1-m['actual']/m['expected']) for m in impact.values() if m.get('expected') and not numeric]
    factors=[]
    if numeric and active and seen[0]['critical']:
        factors.append('critical asset breached the monitored metric contract')
    if not numeric and any(m['critical'] and m['delay_minutes']>m['sla_minutes'] for m in impact.values()):
        factors.append('critical deadline missed')
    if not numeric and any(m['critical'] and m['expected'] and m['actual'] <= m['expected']/2 for m in impact.values()):
        factors.append('critical asset missing at least half its rows')
    if len(impact)>=4: factors.append('four or more measured breaches')
    if not numeric and any(m['delay_minutes']-m['sla_minutes']>=60 for m in impact.values()):
        factors.append('at least an hour beyond the deadline')
    severe=bool(factors)
    severity=('high' if severe else 'medium') if active else (
        'none' if r.cutoff and kind not in ('unknown','unspecified') else 'unknown')
    hypotheses,updates=[],[]
    if active and not numeric and len(paths)>12: missing.append('Upstream component cap reached')
    ordered=[target] if numeric else sorted(paths,key=lambda a:(a not in routes,len(paths[a]),a))
    work=[]
    bindings={}
    # A partition export is a single bounded read. Keep every returned row in the trace.
    runs_by_asset=defaultdict(list)
    selected_by_asset=defaultdict(list)
    if active:
        for row in read('runs','Enumerate attempts in the observed partition',partition=p):
            runs_by_asset[row['asset']].append(row)
        if mode!='latest' and (mode!='single' or any(len(v)>1 for v in runs_by_asset.values())):
            for row in read('manifests','Resolve producer identities across the partition',partition=p):
                selected_by_asset[row['asset']].append(row)
    for asset in (ordered[:12] if active else []):
        rows=runs_by_asset[asset]
        choices={t['run'] for t in rows}
        if not rows or len(choices)!=len(rows) or len(rows)>12:
            missing.append('Need one record per attempt and 1 to 12 attempts for '+asset)
            continue
        manifest=[]
        selected=choices
        verified=False
        if mode=='latest' or (mode=='single' and len(rows)==1):
            verified=True
            selected={max(rows,key=lambda t:t['time'])['run']}
        else:
            _,ranking=choose(producer_options(choices),costs)
            manifest=selected_by_asset[asset]
            updates.append(dict(asset=asset,decision='Compare possible producers',ranking=ranking,
                                refs=[t['ref'] for t in rows+manifest]))
            ids={m['run'] for m in manifest}
            if len(ids)==1 and ids<=choices and all(m['time']>=t['time'] for m in manifest for t in rows if t['run'] in ids):
                selected=ids
                verified=True
            else:
                missing.append('Need unambiguous producing run for '+asset)
                updates.append(dict(asset=asset,decision='Producer unknown or inconsistent',refs=[t['ref'] for t in rows+manifest]))
        work.append((asset,rows,manifest,selected,verified))
        if verified:
            selected_run=next(t for t in rows if t['run'] in selected)
            stamp=max((m['time'] for m in manifest),default=selected_run['time'])
            if asset in impact and stamp>impact[asset]['time']:
                missing.append('Selection after observed impact at '+asset)
            else:
                bindings[asset]=(stamp,selected_run['time'],[selected_run['ref']]+[m['ref'] for m in manifest],selected_run['run'])
    # A downstream execution must be able to consume the selected transfer.
    # Transfer evidence in this schema proves volume or lag only.
    eligible=[] if numeric else eligible_edges(links,bindings,impact,missing)
    transfers=defaultdict(set)
    for edge in eligible: transfers[edge['src'],edge['dst']].add(edge['affected'])
    # A late transfer and a short transfer are different observations.
    # Search separately so a shortcut for one symptom cannot hide another path.
    verified_routes={}
    for symptom in sorted(requested):
        usable=[e for e in eligible if transfers[e['src'],e['dst']]=={True}
                and carries(e,symptom)]
        affected={a:m for a,m in impact.items() if symptom in symptoms(m)}
        verified_routes[symptom]=valid_paths(target,usable,transfers,affected)
    # Successful jobs can publish a bad partition. Check direct effects before
    # scheduling their measurements, never infer a fault from success alone.
    silent=set()
    effect_hints=defaultdict(list)
    if strict and any(a in impact and v and any(t['status']=='ok' and t['run'] in ids for t in rows)
                      for a,rows,m,ids,v in work):
        for effect in read('effects','Find publication effects even on successful jobs',partition=p):
            silent.add((effect['asset'],effect['run']))
            if model and effect['field'] in LOCATION:
                effect_hints[effect['asset'],effect['run']].append(effect)
    candidates=work
    if strict and not numeric:
        candidates=[(a,[row for row in rows if row['status']=='failed' or (a,row['run']) in silent and a in impact],m,ids,v)
                    for a,rows,m,ids,v in work]
    planning=schedule(candidates,read,r.trace,RULES,LOCATION,costs,mode,
        model=model,notes=notes,symptoms=requested,budget=r.budget,deadline=r.deadline,kind=kind,
        effect_hints=effect_hints)
    for asset,rows,manifest,selected,verified in work:
        fallback=routes.get(asset,paths[asset])
        for run in rows:
            rid=run['run']
            scope=dict(asset=asset,partition=p,run=rid)
            refs=[run['ref']]+[m['ref'] for m in manifest]
            if rid not in selected and mode!='eager':
                updates.append(dict(**scope,decision='Excluded by producer selection',refs=refs))
                continue
            if not numeric and strict and run['status']=='ok' and ((asset,rid) not in silent or asset not in impact):
                updates.append(dict(**scope,decision='Successful attempt checked for propagation only',refs=refs))
                continue
            vals=defaultdict(set)
            ids=defaultdict(list)
            def fetch(source):
                for obs in read(source,'Check '+source+' for this attempt',**scope):
                    field=obs['field']
                    if obs['time']>run['time']:
                        missing.append('Measurement after run completion '+rid)
                        continue
                    if field=='unmapped' and (run['status']=='failed' or numeric):
                        missing.append('Unmapped observation on '+rid+' needs review')
                    if LOCATION.get(field)==source:
                        vals[field].add(obs['value'])
                        ids[field].append(obs['ref'])
            # Replay only acquired observations from the scoped reader cache.
            done={source for source in FIELDS if (source,tuple(sorted(scope.items()))) in r.cache}
            for source in sorted(done):
                fetch(source)
            if mode=='eager' and rid not in selected:
                updates.append(dict(**scope,decision='Excluded after collection',refs=refs))
                continue
            pending={}
            for code,(_,left,_,right,extra) in RULES.items():
                needed=[left]+([right] if isinstance(right,str) else [])+([extra[0]] if extra else [])
                if not any(k in vals and LOCATION[k]!='changes' for k in needed): continue
                if left=='http_status' and len(vals.get(left,()))==1 and right not in vals[left]: continue
                if left=='denied' and extra[0] not in vals and ('expired' in vals or 'policy_denied' in vals): continue
                pending[code]=needed
            updates.append(dict(**scope,opened=list(pending),refs=refs))
            if 'changes' not in done and (run['status']=='failed' or strict and pending):
                fetch('changes')
            revision_ok=True
            if any(c[:2] in ("F3","F9") for c in pending) or (pending and signal.get("inspect_code")):
                prior_calls=len(r.trace)
                revisions=read('code','Correlate available source revision metadata',**scope)
                if len(r.trace)==prior_calls: revision_ok=False
                refs.extend(x['ref'] for x in revisions)
                if len({x['revision'] for x in revisions})>1 or any(x['version']!=run['version'] or x['time']>run['time'] for x in revisions):
                    missing.append('Revision mismatch for '+rid)
                    revision_ok=False
            effects=read('effects','Check recorded consequence of the fault',**scope) if strict and pending else []
            rivals=('expired' in vals and 'policy_denied' in vals and vals['expired']==vals['policy_denied']=={1})
            matched=False
            for code,needed in pending.items():
                label,left,op,right,extra=RULES[code]
                evidence=refs+[x for k in needed for x in ids[k]]
                unknown=[k for k in needed if len(vals[k])!=1]
                def value(k): return next(iter(vals[k])) if isinstance(k,str) else k
                if unknown:
                    occurrence='unknown'
                    missing.append(rid+' missing or conflicting '+', '.join(unknown))
                else:
                    ok=op(value(left),value(right)) and (not extra or value(extra[0])==extra[1])
                    occurrence='supported' if ok else 'refuted'
                # A control effective only after the triggering measurement
                # cannot explain it, even when both predate the final effect.
                if occurrence=='supported' and any(
                        r.evidence[ref]['time'] > min(r.evidence[k]['time'] for k in ids[next(field for field in needed if LOCATION[field]!='changes')])
                        for key in needed if LOCATION[key]=='changes' for ref in ids[key]):
                    occurrence='unknown'
                    missing.append(rid+' verify the control effective at measurement time')
                applies=verified and rid in selected and revision_ok
                witnesses={s:r[asset] for s,r in verified_routes.items() if asset in r and asset in bindings}
                path=next(iter(witnesses.values()),fallback)
                chain=[asset]+[e['dst'] for e in path]
                evidence.extend(ref for a in chain[1:] if a in bindings for ref in bindings[a][2])
                propagation=(bool(witnesses) and all(transfers[e['src'],e['dst']]=={True} for e in path) and all(a in impact for a in chain)
                    and [run['time']]+[impact[a]['time'] for a in chain]==sorted([run['time']]+[impact[a]['time'] for a in chain]))
                explained,tier,reason=[],'unresolved',''
                if occurrence=='supported' and applies and propagation:
                    failures=[]
                    for symptom,steps in witnesses.items():
                        nodes=[asset]+[e['dst'] for e in steps]
                        result,level,gap=explain(run,code,[k for k in needed if LOCATION[k]!='changes'],
                            effects,{symptom},nodes,impact,[r.evidence[x]['time'] for k in needed for x in ids[k]],strict,steps)
                        if gap: failures.append(gap)
                        if result:
                            if not explained: path,chain=steps,nodes
                            explained.extend(result)
                            tier=level
                            evidence.extend(e['ref'] for e in steps)
                            evidence.extend(impact[a]['ref'] for a in nodes)
                            evidence.extend(ref for a in nodes[1:] for ref in bindings[a][2])
                    if not explained: reason=' / '.join(dict.fromkeys(failures))
                    evidence.extend(e['ref'] for e in effects if e['field'] in needed)
                    if rivals and code in ('F5','F5b'):
                        explained,tier,reason=[],'unresolved','Disambiguate expiry and policy denial for '+rid
                        evidence.extend(ids['expired']+ids['policy_denied'])
                    if reason: missing.append(rid+' '+reason)
                support=bool(explained)
                if occurrence=='supported' and not propagation: missing.append('Verify impact path from '+asset)
                if support:
                    matched=True
                hypotheses.append(dict(**scope,code=code[:2],rule=code,mechanism=label,explained=explained,basis=tier,occurrence=occurrence,
                    applicability='selected' if applies else 'ambiguous',propagation='observed' if propagation else 'unverified',
                    path=chain,verdict='supported' if support else 'refuted' if occurrence=='refuted' else 'unresolved',
                    symptom_paths={s:[asset]+[e['dst'] for e in witnesses[s]] for s in explained},
                    refs=list(dict.fromkeys(evidence+[e['ref'] for e in path]+[impact[a]['ref'] for a in chain if a in impact]))))
            if (numeric or run['status']=='failed') and not matched:
                # Keep measurements attached even when no template recognizes them.
                refs=list(dict.fromkeys(refs+[k for k,obs in r.evidence.items()
                    if obs['source'] in FIELDS and all(obs.get(f)==v for f,v in scope.items())]))
                if not pending:
                    revisions=read('code','Check revision context for an unfamiliar failure',**scope)
                    refs.extend(x['ref'] for x in revisions)
                    missing.append('Need a measured failure condition and applicable limit for '+asset+' / '+rid)
                prior=read('history','Seek comparable incidents as context only',asset=asset)
                missing.append('Need additional telemetry for attempt '+rid)
                hypotheses.append(dict(**scope,mechanism='Unclassified failure',verdict='unresolved',refs=refs+[x['ref'] for x in prior]))
    # A single publication event cannot establish multiple independent losses.
    by_execution=defaultdict(list)
    for h in hypotheses:
        if h['verdict']=='supported':
            by_execution[h['asset'],h['run']].append(h)
    for (a,run_id),claims in by_execution.items():
        if len(claims)<2: continue
        for h in claims:
            if any(set(h['explained']) & set(other['explained']) for other in claims if other is not h):
                h.update(verdict='unresolved',basis='competing explanations')
                missing.append('Separate competing effects on '+a+' / '+run_id)
    accepted=[h for h in hypotheses if h['verdict']=='supported']
    classes=list(dict.fromkeys(h['code'] for h in accepted))
    causes=[h['mechanism']+' at '+h['asset']+' / '+h['run'] for h in accepted]
    unexplained=requested-{kind for h in accepted for kind in h['explained']}
    if (strict or kind=='volume_or_freshness') and accepted and unexplained:
        missing.append('Unexplained symptom '+', '.join(sorted(unexplained)))
    if active and not causes: missing.append('Need measurements distinguishing the remaining mechanisms')
    for h in hypotheses:
        updates.append(dict(asset=h['asset'],run=h['run'],decision=h['verdict'],
                            mechanism=h['mechanism'],refs=h['refs']))
    missing=list(dict.fromkeys(missing))
    status=('partial' if missing else 'diagnosed') if causes else 'inconclusive' if active or missing else 'false alarm'
    measured=bool(accepted) and all(h['basis']=='measured' and all('src_run' in r.evidence[k] for k in h['refs'] if r.evidence[k]['source']=='edges') for h in accepted)
    confidence='low' if missing else 'high' if measured or not active else 'medium'
    basis=('Unresolved checks or contradictory evidence limit the conclusion.' if missing else
           'Run selection, measured consequences and consumption records support this assessment.' if measured else
           'Conditional on the failed run preventing publication. Direct effect or consumption evidence is incomplete.' if active else
           'The measured alert contract was satisfied at the observation time.')
    summary=' / '.join(causes) or ('Target meets the exported contract' if status=='false alarm' else 'Insufficient evidence to assign a cause')
    if accepted and not measured: summary='Conditional attribution · '+summary
    if accepted and unexplained: summary+=' · Unexplained '+', '.join(sorted(unexplained))
    if not active and status=='false alarm': summary='Reported contract met at observation time'
    if not active and status=='inconclusive': summary='Unable to verify the reported alert'
    if kind=='unspecified' and r.cutoff and not active:
        summary='Row count and arrival meet delivery limits. The sender must identify the alert before clearance.'
    timeline=sorted([dict(time=o.get('time',o.get('consumed_at')),source=o['source'],
                          asset=o.get('asset',o.get('dst')),ref=k)
                     for k,o in r.evidence.items() if 'time' in o or 'consumed_at' in o],
                    key=lambda x:x['time'])
    alerts=signal['alerts']
    identity=[target,p,r.cutoff or 'unknown']
    if numeric:
        identity.extend([kind,signal.get('metric_id','unknown')])
        if active and not accepted:
            updates.append(dict(asset=target,decision='Compare the measured deviation with run-level causes',
                                refs=[signal['ref'],seen[0]['ref']]))
            missing.append('Need a selected execution and a measured effect matching this metric, value and unit')
    return dict(planning=planning,incident_id='/'.join(identity),incident=active if r.cutoff and kind!='unknown' and (active or kind!='unspecified') else None,requested_symptoms=sorted(requested),unexplained_symptoms=sorted(unexplained),
        failure_domains=[DOMAINS[c] for c in classes] or (['Unknown'] if active else []),
        review_state='Human review only',signal=signal,duplicate_alerts=len(alerts)-len(set(alerts)),detection=seen,status=status,summary=summary,
        classification=', '.join(classes) or ('unclassified' if active else status),classes=classes,severity=severity,
        impact=sorted(impact),impact_evidence=list(impact.values()),first_observed=min(impact,key=lambda a:impact[a]['time'],default=None),
        dependencies=links,downstream=sorted(downstream),causes=causes,hypotheses=hypotheses,confidence=confidence,
        severity_factors=factors if active else [], max_loss_percent=round(100*max(losses,default=0),2),
        rationale=basis+(' High severity because of '+', '.join(factors)+'.' if factors and active else
                        ' Measured breach below high-severity thresholds.' if active else ''),
        missing=missing,timeline=timeline,trace=r.trace,evidence=r.evidence,updates=updates,mode=mode)

def investigate(folder,budget=50,mode='adaptive',costs=None,model=None,notes=()):
    start,cpu=time.perf_counter(),time.process_time()
    tracemalloc.start()
    try:
        if type(budget)!=int or not 3<=budget<=100: raise ValueError('Invalid read budget')
        d=diagnose(Reader(folder,budget),mode,{**COST,**(costs or {})},model,notes)
        d['usage_policy']=dict(read_limit=budget,costs={**COST,**(costs or {})})
        d['usage']=dict(model='RSEO symbolic 4.0',model_invocations=1,tokens=0,external_calls=0,tool_calls=len(d['trace']),
            bytes_read=sum(e.get('bytes_read',0) for e in d['trace']),records_returned=len(d['evidence']),
            elapsed_ms=round((time.perf_counter()-start)*1000,3),cpu_ms=round((time.process_time()-cpu)*1000,3),
            peak_python_bytes=tracemalloc.get_traced_memory()[1])
        plan=d['planning'] or {}
        d['usage'].update(local_model_calls=plan.get('calls',0),tokens=plan.get('tokens',0))
        return d
    finally: tracemalloc.stop()

def export(d,folder,out):
    from render import render
    folder,out=Path(folder).resolve(),Path(out).resolve()
    if folder==out or folder in out.parents or any((out/(k+'.json')).exists() for k in SCHEMA): raise PermissionError()
    out.mkdir(exist_ok=True,parents=True)
    files={out/'diagnosis.json':json.dumps(d,indent=2),out/'index.html':render(d)}
    for f in files:
        if f.is_symlink() or (f.exists() and (not f.is_file() or f.stat().st_nlink!=1)): raise PermissionError()
    for f,body in files.items(): f.write_text(body,encoding='utf8')

if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('folder',nargs='?',default='samples/12')
    cli.add_argument('--out',default='results')
    cli.add_argument('--budget',type=int,choices=range(3,101),default=50,metavar='3..100')
    args=cli.parse_args()
    try:
        report=investigate(args.folder,args.budget)
        export(report,args.folder,args.out)
        print(report['status'],report['summary'],report['usage']['tool_calls'],'reads')
        print(Path(args.out)/'index.html')
    except (ValueError,TypeError,KeyError,IndexError,OSError,RecursionError) as exc:
        sys.exit('Rejected input or inaccessible output ('+type(exc).__name__+')')
