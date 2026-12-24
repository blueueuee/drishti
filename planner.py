"""Bounded experiment selection. One candidate pair per binary verdict.
A read separates a pair only when completing the outstanding predicate can
distinguish true from false. Independent faults may coexist.
"""
from fractions import Fraction
from itertools import combinations
from collections import deque, defaultdict

COST = {'logs': 2, 'profiles': 3, 'changes': 1, 'code': 2, 'manifests': 1}

def choose(options,costs):
    ranked=[]
    for source,(pairs,gaps) in sorted(options.items()):
        cost=costs[source]
        if type(cost) is not int or cost<=0: raise ValueError('Invalid read cost')
        ranked.append(dict(source=source,pairs=sorted(set(pairs)),checks=sorted(set(gaps)),cost=cost))
    def score(row):
        return (Fraction(len(row['pairs']),row['cost']),Fraction(len(row['checks']),row['cost']))
    return max(ranked,key=score)['source'],ranked

def producer_options(runs):
    return {'manifests':([' vs '.join(x) for x in combinations(sorted(runs)+['[other]'],2)],['producer'])}

def experiments(values,done,rules,location):
    # Explore symptom sources even when the failure does not match a known playbook.
    options={s:([],['explore '+s]) for s in ('logs','profiles') if s not in done}
    for code,(_,left,op,right,extra) in rules.items():
        fields=[left]+([right] if isinstance(right,str) else [])+([extra[0]] if extra else [])
        if not any(k in values and location[k]!='changes' for k in fields): continue
        remaining=[k for k in fields if k not in values]
        for k in remaining:
            source=location[k]
            if source in done: continue
            pairs,gaps=options.setdefault(source,([],[]))
            gaps.append(k)
            if any(len(values[f])!=1 for f in fields if f in values): continue
            if any(location[f]!=source for f in remaining): continue
            if extra and extra[0] in values and extra[1] not in values[extra[0]]: continue
            if left in values and (not isinstance(right,str) or right in values):
                threshold=next(iter(values[right])) if isinstance(right,str) else right
                if not op(next(iter(values[left])),threshold): continue
            pairs.append(code+' holds vs fails')
    return options

def valid_paths(target,links,transfers,impact):
    # Filter BEFORE searching, so an invalid shortcut cannot hide a longer path.
    # Each edge is visited at most once. Sorted BFS gives a stable witness.
    incoming=defaultdict(list)
    for edge in links:
        a,b=edge['src'],edge['dst']
        if (transfers[a,b]=={True} and a in impact and b in impact
                and impact[a]['time']<=impact[b]['time']):
            incoming[b].append(edge)
    routes={target:[]}
    queue=deque([target])
    while queue:
        node=queue.popleft()
        for edge in sorted(incoming[node],key=lambda e:e['src']):
            if edge['src'] not in routes:
                routes[edge['src']]=[edge]+routes[node]
                queue.append(edge['src'])
    return routes

def schedule(work, read, trace, rules, location, costs, mode):
    """Choose the next scoped query across executions. Keep conflicting readings."""
    states={}
    for asset,rows,_,selected,verified in work:
        for row in rows:
            if row['run'] in selected or mode=='eager':
                states[asset,row['run']]=(row,defaultdict(set),set(),verified)
    while True:
        candidates=[]
        for (asset,rid),(row,values,done,verified) in states.items():
            options=experiments(values,done,rules,location)
            if not options: continue
            source,ranking=choose(options,costs)
            if mode=='fixed':
                source=next(s for s in ('logs','profiles','changes') if s in options)
            best=next(q for q in ranking if q['source']==source)
            # Unbound failures remain exploratory. Prefer known failed attempts on ties.
            score=(Fraction(len(best['pairs']) if verified else 0,best['cost']),
                   Fraction(len(best['checks']),best['cost']),verified,row['status']=='failed')
            candidates.append((score,asset,rid,source,ranking))
        if not candidates: return
        _,a,rid,s,ranking=(candidates[0] if mode=='fixed' else max(candidates,key=lambda x:x[0]))
        row,values,done,_=states[a,rid]
        before=len(trace)
        observations=read(s,'Test outstanding conditions for this attempt',asset=a,partition=row['partition'],run=rid)
        if len(trace)==before: return
        trace[-1].update(ranking=ranking,policy=mode,
                         alternatives=[dict(asset=b,run=r,source=q,separation=str(rank[0]),coverage=str(rank[1]))
                                       for rank,b,r,q,_ in candidates])
        done.add(s)
        for obs in observations:
            if obs['time']<=row['time'] and location.get(obs['field'])==s:
                values[obs['field']].add(obs['value'])
