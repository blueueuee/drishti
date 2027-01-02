"""Evidence-bound proposed changes. This module has no execution tools."""
import json
from collections import defaultdict, deque
from operator import gt
from drishti import RULES, LOCATION, carries
from causal import eligible_edges, explain, symptoms


def check_paths(d,h,rows,scoped,fields):
    # Rebuild each causal path from its citations instead of trusting verdict flags.
    paths=h['symptom_paths']
    if not paths or set(paths)!=set(h['explained']) or h['path'] not in paths.values():
        raise ValueError('incomplete symptom paths')
    if h['partition']!=d['signal']['partition'] or h['basis'] not in ('measured','conditional'):
        raise ValueError('inconsistent scope')
    # Include policy timestamps too. A limit introduced after the effect cannot
    # establish that the publication failed under that limit.
    observed=[r['time'] for r in scoped if r['source'] in ('logs','profiles','changes')]
    effects=[r for r in scoped if r['source']=='effects']
    citations=set(h['refs'])
    for symptom,path in paths.items():
        if (not path or len(set(path))!=len(path) or path[0]!=h['asset']
                or path[-1]!=d['signal']['asset'] or symptom not in d['requested_symptoms']):
            raise ValueError('wrong endpoints')
        if symptom == 'metric' and len(path) != 1:
            raise ValueError('metric attribution requires a direct observation')
        bindings,impact={},{}
        for asset in path:
            local=[r for r in rows if r.get('asset')==asset and r.get('partition')==h['partition']]
            attempts=[r for r in local if r['source']=='runs']
            metrics=[r for r in local if r['source']=='metrics']
            manifests=[r for r in local if r['source']=='manifests']
            if len(attempts)!=1 or len(metrics)!=1 or not manifests:
                raise ValueError('missing producer or metric')
            run,metric=attempts[0],metrics[0]
            # Compare the selected run against all retrieved selections. A
            # narrowed citation list cannot resolve a conflicting manifest.
            for ref,row in d['evidence'].items():
                if row.get('asset')!=asset or row.get('partition')!=h['partition']:
                    continue
                if row.get('run') == run['run'] and ref not in citations:
                    if row['source']=='runs':
                        raise ValueError('omitted selected attempt')
                    if asset==h['asset'] and row['source']=='code':
                        raise ValueError('omitted revision evidence')
                if row['source']=='manifests' and ref not in citations:
                    raise ValueError('omitted producer selection')
                if (row['source']=='metrics' and row['time']<=d['detection'][0]['time']
                        and ref not in citations):
                    raise ValueError('omitted metric')
            if (any(m['run']!=run['run'] or not run['time']<=m['time']<=metric['time'] for m in manifests)
                    or symptom not in symptoms(metric)):
                raise ValueError('inconsistent producer or impact')
            if asset==h['asset']:
                origin=run
                changes=[r for r in scoped if r['source']=='code']
                if (len({r['revision'] for r in changes})>1 or
                        any(r['version']!=run['version'] or r['time']>run['time'] for r in changes)):
                    raise ValueError('incompatible revision')
                if run['run']!=h['run'] or not observed or max(observed)>run['time']:
                    raise ValueError('measurement scope')
            impact[asset]=metric
            bindings[asset]=(max(m['time'] for m in manifests),run['time'],[],run['run'])
        issues=[]
        # A single cited edge cannot override an incompatible observation
        # about the same transfer. Discarded consumer retries remain irrelevant.
        hops=set(zip(path,path[1:]))
        transfers=[r for r in d['evidence'].values()
                   if r['source']=='edges' and (r['src'],r['dst']) in hops]
        eligible=eligible_edges(transfers,bindings,impact,issues)
        if issues or any(not r['affected'] for r in eligible):
            raise ValueError('conflicting transfer evidence')
        edges=[r for r in rows if r['source']=='edges' and r in eligible]
        steps=[]
        for a,b in zip(path,path[1:]):
            candidates=[r for r in edges if r['src']==a and r['dst']==b and r['affected'] and carries(r,symptom)]
            if issues or not candidates or impact[a]['time']>impact[b]['time']:
                raise ValueError('missing or invalid transfer proof')
            steps.append(candidates[0])
        supported,level,_=explain(origin,h['rule'],fields,effects,{symptom},path,impact,
                                  observed,h['basis']=='measured',steps)
        if symptom not in supported or level!=h['basis']:
            raise ValueError('publication effect does not explain symptom')


# Minimum change, prerequisite, risk, validation, rollback, rejected shortcut.
PLAYBOOK = {
'F1': ('Reduce work on the timed-out stage or partition its input.', 'Obtain stage timing and a safe partition key.', 'Skew or duplicate processing', 'Duration within timeout and output reconciles', 'Restore the prior partition strategy and checkpoint.', 'Raise timeout without checking capacity'),
'F1b': ('Move the blocked job to an approved capacity window.', 'Check overlap and pool quotas.', 'Other jobs may wait longer', 'Queue time within limit for a full cycle', 'Restore prior schedule and pool assignment.', 'Bypass queue controls'),
'F2': ('Restore the required columns at the producer boundary.', 'Confirm field names and types with the contract owner.', 'Renaming may break newer consumers', 'All required fields present with valid values', 'Revert mapping and retain the last compatible snapshot.', 'Fill missing columns with arbitrary defaults'),
'F2b': ('Align incompatible fields to the agreed schema version.', 'Inspect type pairs and lossless conversion rules.', 'Truncation or precision loss', 'Zero type errors and round-trip values match', 'Restore the previous schema mapping.', 'Disable strict validation'),
'F3': ('Restore one matching lookup record per key before the join.', 'Confirm the join key, expected multiplicity and authoritative tie-break rule. Inspect the SQL and check for missing matches before editing.', 'Discarding legitimate matches can undercount shipments', 'Exactly one valid match per input row, including repeated lookup keys. Compare key multiplicities and values, then confirm quarantine clears', 'Restore the verified transformation revision and retain the quarantined input.', 'Apply DISTINCT or disable uniqueness checks'),
'F3b': ('Correct the row-dropping filter or unmatched join path.', 'Identify rejected input keys and confirm the intended retention rule.', 'Invalid rows may be reintroduced', 'All required input keys survive exactly as specified', 'Restore the prior predicate and isolate the new output.', 'Pad the output with empty rows'),
'F4': ('Defer affected requests until health recovers or use an approved healthy endpoint.', 'Verify provider status and endpoint parity.', 'Failover can cause duplicate delivery or latency', 'Healthy probes and zero service errors on the affected path', 'Return traffic to the previously verified endpoint after recovery.', 'Repeat requests without bounds'),
'F4b': ('Smooth request bursts within the approved quota.', 'Confirm quota window and consumer priorities.', 'Backlog growth', 'No rejected requests through the next quota window', 'Restore previous pacing and preserve queued requests.', 'Raise quota without cost review'),
'F5': ('Request renewal of the expired identity through its owner.', 'Verify principal, expiry and resource binding.', 'An incorrect identity could interrupt other consumers', 'Authorized read succeeds and unrelated permissions remain unchanged', 'Withdraw the replacement and use an approved valid fallback identity.', 'Grant administrator access'),
'F5b': ('Request only the missing read scope for the affected resource.', 'Verify intended entitlement and policy owner.', 'Excessive privileges', 'Intended read succeeds while disallowed operations remain denied', 'Restore previous policy revision.', 'Remove the access policy'),
'F6': ('Reduce batch size or bound the memory-heavy step.', 'Inspect peak allocation and concurrency.', 'Lower throughput', 'Peak memory below limit with unchanged output', 'Restore prior batch and worker settings.', 'Increase memory globally'),
'F6b': ('Reduce temporary spill or reserve bounded workspace.', 'Verify disk ownership and retention requirements.', 'Storage cost and slower processing', 'Peak requested space fits capacity with headroom', 'Restore previous workspace allocation after verifying retained data.', 'Delete unverified files'),
'F7': ('Respect upstream pacing with bounded backoff and jitter.', 'Confirm rate window, retry hints and idempotency.', 'Longer delivery and duplicate requests', 'No 429 responses at representative load and no duplicate deliveries', 'Restore the prior retry policy and pause excess demand.', 'Use unlimited retries'),
'F7b': ('Reduce upstream request size and bound retries to the service deadline.', 'Confirm gateway timing and idempotency.', 'More calls may increase load', 'No 504 responses and latency stays within the deadline', 'Restore prior request sizes and timeout policy.', 'Retry non-idempotent calls blindly'),
'F8': ('Correct the null-producing mapping or restore the verified source field.', 'Inspect missing keys and required-field semantics.', 'Invented values could corrupt reporting', 'Null count within the agreed allowance and keys reconcile', 'Revert field mapping and retain suspect records separately.', 'Replace every null with zero'),
'F8b': ('Restore uniqueness using the authoritative key and version policy.', 'Confirm duplicate provenance and tie-break policy.', 'Legitimate updates could be dropped', 'Duplicate count within allowance and latest valid versions retained', 'Restore previous key policy and preserve all source versions.', 'Keep the first row arbitrarily'),
'F9': ('Isolate the exception against the last working revision before proposing a narrow correction.', 'Verify the failing path with an exception trace and revision diff. Timing alone cannot prove a faulty commit.', 'Reverting unrelated fixes', 'Regression case succeeds with no exceptions and matching outputs', 'Restore the last compatible verified artifact.', 'Revert the entire repository'),
'F9b': ('Pin the dependency to a compatible supported release.', 'Check lockfile, required API and transitive constraints.', 'Incompatibility with downstream libraries', 'Import succeeds and the dependency satisfies its minimum version', 'Restore prior verified lockfile and runtime together.', 'Upgrade every dependency'),
'F8c': ('Restore the measured quality indicator to its declared upper bound.', 'Obtain the indicator definition, units and owning transformation.', 'Optimizing the wrong indicator can hide data loss', 'Indicator within limit and all expected keys present', 'Restore the prior verified quality mapping and retain rejected records.', 'Relax the limit without owner review')
}


def check(d,h):
    # Re-evaluate the predicate from retrieved rows, never a proposed explanation.
    rule=h['rule']
    label,left,op,right,extra=RULES[rule]
    if h['mechanism']!=label or h['occurrence']!='supported':
        raise ValueError('unverified mechanism')
    if not h['refs'] or not all(k in d['evidence'] for k in h['refs']):
        raise ValueError('dangling evidence')
    rows=[d['evidence'][k] for k in h['refs']]
    scoped=[r for r in rows if all(r.get(k)==h[k] for k in ('asset','partition','run'))]
    # Do not let omitted citations hide a conflicting reading.
    retrieved=[r for r in d['evidence'].values()
               if all(r.get(k)==h[k] for k in ('asset','partition','run'))]
    # Effects may be returned by both the partition sweep and the subsequent
    # run-scoped read. Require the same values even when row IDs differ.
    cited_effects={r['row']:r for r in scoped if r['source']=='effects'}
    for row in retrieved:
        if (row['source']=='effects' and row.get('field') in (left,right,extra[0] if extra else None)
                and cited_effects.get(row['row'])!=row):
            raise ValueError('uncited publication effect')
    def value(field):
        if not isinstance(field,str):
            return field
        values={r['value'] for r in scoped if r['source']==LOCATION[field] and r['field']==field}
        observed={r['value'] for r in retrieved if r['source']==LOCATION[field] and r['field']==field}
        if len(values)!=1 or values!=observed:
            raise ValueError('ambiguous measurement')
        return values.pop()
    if (h['verdict']!='supported' or h['applicability']!='selected' or h['propagation']!='observed'
        or not h['explained'] or h['path'][0]!=h['asset'] or h['path'][-1]!=d['signal']['asset']
        or not {'runs','manifests'}<={r['source'] for r in scoped}
        or not op(value(left),value(right)) or extra and value(extra[0])!=extra[1]):
        raise ValueError('unsupported recommendation')
    fields=[f for f in (left,right,extra[0] if extra else None) if f in LOCATION and LOCATION[f]!='changes']
    # A threshold may appear on either side of the predicate (e.g. the
    # minimum required schema size is on the left). Re-check effective time
    # across all retrieved records, including omitted repeats of the same value.
    measured_at=min(r['time'] for r in retrieved if r['source']==LOCATION[fields[0]]
                    and r.get('field')==fields[0])
    controls={left,right,extra[0] if extra else None}
    if any(r['time']>measured_at for r in retrieved
           if r['source']=='changes' and r['field'] in controls):
        raise ValueError('control postdates measurement')
    check_paths(d,h,rows,scoped,fields)
    return scoped,value(left),value(right)


def exposure(d,h):
    """Count distinct dependencies, including branches outside the diagnosed path.

    Reachability estimates possible scope only. A consumer may use another
    version or an unaffected partition. Edges cite a spanning tree to avoid
    inflating counts in retries, diamonds and cycles.
    """
    graph=defaultdict(list)
    for ref,row in d['evidence'].items():
        if row['source']=='edges':
            graph[row['src']].append((row['dst'],ref))
    reached={h['asset']}
    frontier=deque(reached)
    refs=[]
    while frontier:
        for dst,ref in graph[frontier.popleft()]:
            if dst not in reached:
                reached.add(dst)
                refs.append(ref)
                frontier.append(dst)
    path={a for nodes in h['symptom_paths'].values() for a in nodes}
    if not path<=reached:
        raise ValueError('unreachable target')
    return dict(verified_path=sorted(path),potential=sorted(reached-path),
                path_count=len(path),potential_count=len(reached-path),
                refs=list(dict.fromkeys(h['refs']+refs)),
                limitation='Path includes the origin. Other reachable assets are possible exposure only. '
                           'The estimate is limited to exported dependencies and the stated attribution basis.')


def strategies(d,h,action,pre,risk,shortcut,radius):
    """Order responses by supporting evidence and urgency, without a cost model."""
    target=d['detection'][0]
    measured=h['basis']=='measured' and all(
        'src_run' in d['evidence'][ref] for ref in h['refs'] if d['evidence'][ref]['source']=='edges')
    urgent=d['severity']=='high' or target['critical'] or bool(radius['potential_count'])
    scope=f"{h['asset']} / {h['run']} in partition {h['partition']}"
    def option(kind,act,reason,condition,eligible,refs):
        return dict(kind=kind,action=act,reason=reason,condition=condition,
                    eligible=eligible,refs=list(refs),applied=False)
    repair=option('correct',action,
        f"Address {h['mechanism'].lower()} at {scope}. Limit the review to this producer and validate its consumers.",
        pre,measured,h['refs'])
    defer=option('wait','Keep the current state and request a fresh measurement at the next observation.',
        'A further observation can distinguish recovery from a persistent breach. Waiting risks another missed delivery.',
        'Only if the owner confirms spare time before the next deadline and no unsafe publication.',not urgent,h['refs'])
    escalate=option('escalate','Ask the owner to verify the affected run and its consumers before widening the change.',
        ('High severity, a critical target or additional reachable consumers can make waiting risky.' if urgent else
         'Escalate if the producer cannot be verified by the next observation.'),
        'Supply the recorded measurements and confirm publication, consumption and ownership.',True,radius['refs'])
    contain=option('contain','Consider isolating the affected partition from further publication.',
        'Limits the spread of suspect results while the correction is reviewed. Consumers may receive stale data.',
        'Only when a safe hold is available, dependencies are known and the owner accepts the delay.',
        measured and urgent,radius['refs'])
    reject=option('reject',shortcut,risk+'. This shortcut cannot establish contract recovery.',
                  'Excluded from the proposal.',False,h['refs'])
    # A conditional explanation never outranks verification. A critical or
    # widely exposed incident gets containment ahead of waiting.
    if measured:
        order=[repair,contain,escalate,defer] if urgent else [repair,defer,escalate,contain]
    else:
        order=[escalate,defer,repair,contain] if urgent else [defer,escalate,repair,contain]
    return [dict(item,rank=i) for i,item in enumerate(order+[reject],1)]


def validation_goal(target,signal):
    if signal['kind'] not in ('volume','freshness','volume_or_freshness','unspecified'):
        relation={'min':'at least','max':'at most','equal':'equal to'}[target['comparison']]
        return (f"Re-measure {target['metric_id']} on {target['asset']} in the same units and window. "
                f"Require {relation} {target['limit']} {target['unit']}. Confirm the original symptom clears.")
    return (f"Reconcile {target['asset']} to {target['expected']} rows and delay at most "
            f"{target['sla_minutes']} min. Compare keys and values before release.")


def metric_gap(target,explained):
    if 'metric' not in explained:
        return None
    return dict(observed=target['observed'],limit=target['limit'],unit=target['unit'],
                comparison=target['comparison'],gap=abs(target['observed']-target['limit']),
                direction='reduce' if target['observed']>target['limit'] else 'increase',
                assumption='Minimum distance to the alert threshold. The effect of a proposed change is unknown.',
                refs=[target['ref']])


def proposal(d,h):
    rows,observed,limit=check(d,h)
    rule=h['rule']
    action,pre,risk,validation,undo,shortcut=PLAYBOOK[rule]
    revision=next((r['revision'] for r in rows if r['source']=='code'),None)
    # A cited inspection locates a candidate file at this run's revision.
    # It adds no credit to occurrence, causality or authorization.
    location_fields=('repository_id','file_id','revision','inspection')
    locations=[{k:r[k] for k in location_fields} for r in rows
               if r['source']=='code' and all(r.get(k) for k in location_fields)]
    target=d['detection'][0]
    tests=[validation,validation_goal(target,d['signal'])]
    radius=exposure(d,h)
    options=strategies(d,h,action,pre,risk,shortcut,radius)
    assumptions=['The sampled run represents the affected partition. Verify the exact change location and owner separately.']
    if locations:
        assumptions.append('The inspected files are review candidates. Inspection alone cannot identify a faulty edit.')
    if h['basis']=='conditional':
        assumptions.append('The failed attempt prevented publication. Confirm its effect and each transfer before proposing any change.')
    prediction=None
    if rule=='F3':
        prediction=dict(type='Analytical projection only',observed_join_rows=observed,
            assumption='Every input row has exactly one valid lookup match and the join has no other row-changing operation.',
            projected_join_rows=limit,excess_rows=observed-limit,
            rationale='Excess rows are a net count. Missing matches can offset extra matches. The projection cannot prove downstream recovery.')
    elif rule in ('F2','F3b','F9b'):
        prediction=dict(type='Necessary minimum only',observed=limit,minimum=observed,
                        required_increase=observed-limit,unit=RULES[rule][3],
                        assumption='The declared requirement stays fixed. Filling the gap alone does not prove recovery.')
    elif RULES[rule][2] is gt and isinstance(RULES[rule][3],str):
        prediction=dict(type='Necessary bound only',observed=observed,upper_bound=limit,
                        required_reduction=observed-limit,unit=RULES[rule][1],
                        assumption='The measured contract is unchanged. Meeting it alone does not prove recovery.')
    if prediction:
        assumptions.append(prediction['assumption'])
    return dict(rule=rule,asset=h['asset'],run=h['run'],partition=h['partition'],revision=revision,source_locations=locations,
        action=action,why=h['mechanism'],basis=h['basis'],preconditions=pre,risks=[risk],
        impact=radius['verified_path'],blast_radius=radius,strategies=options,
        selection_reason=options[0]['reason'],assumptions=assumptions,contract_gap=metric_gap(target,h['explained']),
        validation=tests,rollback=undo,refs=h['refs'],projection=prediction,
        alternatives=[dict(option=o['action'],verdict='Reject' if o['kind']=='reject' else
                           'Review' if o['eligible'] else 'Withheld',reason=o['reason'])
                      for o in options if o['kind']!='correct'],
        applied=False)


def recommend(d):
    if d['status']=='false alarm':
        return dict(disposition='No change',reason='The reported contract was met. Monitor the next delivery.',plans=[])
    if d['status']!='diagnosed' or d['missing'] or d['unexplained_symptoms']:
        reason=('Escalate to the service owner for missing evidence before the next delivery.'
                if d['severity']=='high' else
                'Wait for a complete observation or request reinvestigation. Evidence does not yet justify a change.')
        return dict(disposition='Investigate further',reason=reason,
                    missing=d['missing']+['Trace the unresolved '+s+' breach through a matching publication effect.'
                                          for s in d['unexplained_symptoms']],plans=[])
    plans=[proposal(d,h) for h in d['hypotheses'] if h['verdict']=='supported']
    if not plans:
        raise ValueError('no supported cause')
    conditional=(d['confidence']!='high' or any(
        not next(o['eligible'] for o in p['strategies'] if o['kind']=='correct') for p in plans))
    return dict(disposition='Conditional proposal' if conditional else 'Proposed change',
        reason='Verify publication and consumption before approval.' if conditional else
               'Review prerequisites before any separate engineering action.',plans=plans)


def verify(d,recommendation):
    retrieved=set()
    for t in d['trace']:
        for ref in t['refs']:
            row=d['evidence'].get(ref)
            if (not row or ref in retrieved or row['source']!=t['tool']
                    or any(row.get(k)!=v for k,v in t['filters'].items())):
                raise ValueError('trace does not match evidence')
            retrieved.add(ref)
    if retrieved!=set(d['evidence']):
        raise ValueError('untraced evidence')
    if any(ref not in retrieved for h in d['hypotheses'] for ref in h['refs']):
        raise ValueError('unretrieved evidence')
    complete = d['status']=='diagnosed' and not d['missing'] and not d['unexplained_symptoms']
    if complete or d['status']=='false alarm' or recommendation['plans']:
        check_contract(d,recommendation)
    if json.dumps(recommendation,sort_keys=True)!=json.dumps(recommend(d),sort_keys=True):
        raise ValueError('proposal differs from verified rules')


def check_prediction(h, plan, target, measured, threshold):
    """Check the operator-facing numbers even if proposal generation regresses."""
    rule=h['rule']
    if (any(plan.get(k)!=h[k] for k in ('asset','partition','run','rule','refs','basis'))
            or not plan.get('validation') or not plan.get('rollback')
            or any(s.get('applied') is not False for s in plan['strategies'])):
        raise ValueError('invalid plan scope or safeguards')
    options=plan['strategies']
    if (len(options)!=5 or {s.get('kind') for s in options}!=
            {'correct','contain','wait','escalate','reject'} or options[0].get('eligible') is not True):
        raise ValueError('invalid strategy set')
    for option in options:
        if not option.get('eligible'):
            continue
        kind=option['kind']
        if (kind=='reject' or (kind in ('correct','contain') and h['basis']!='measured')
                or (kind=='wait' and target['critical'])):
            raise ValueError('unsafe strategy')
    _,left,op,right,_=RULES[rule]
    expected=None
    if rule=='F3':
        expected=dict(observed_join_rows=measured,projected_join_rows=threshold,
                      excess_rows=measured-threshold)
    elif rule in ('F2','F3b','F9b'):
        expected=dict(observed=threshold,minimum=measured,unit=right,
                      required_increase=measured-threshold)
    elif op is gt and isinstance(right,str):
        expected=dict(observed=measured,upper_bound=threshold,unit=left,
                      required_reduction=measured-threshold)
    gap=None
    if 'metric' in h['explained']:
        delta=target['limit']-target['observed']
        gap={k:target[k] for k in ('observed','limit','unit','comparison')}
        gap.update(direction='increase' if delta>0 else 'reduce',gap=abs(delta),refs=[target['ref']])
    for key,required in [('projection',expected),('contract_gap',gap)]:
        actual=plan.get(key)
        if required is None:
            if actual is not None:
                raise ValueError('unsupported '+key)
        elif (not isinstance(actual,dict) or not actual.get('assumption')
              or any(type(actual.get(k)) is not type(v) or actual[k]!=v for k,v in required.items())):
            raise ValueError('inconsistent '+key)


def check_contract(d,recommendation):
    """Derive the required coverage from the observations, before comparing plans."""
    signal=d['signal']
    if len(d['detection'])!=1 or d['missing'] or d['unexplained_symptoms']:
        raise ValueError('incomplete investigation')
    target=d['detection'][0]
    for source,claim in [('signal',signal),('metrics',target)]:
        row=d['evidence'].get(claim['ref'],{})
        if (row.get('source')!=source or
                {k:v for k,v in row.items() if k not in ('source','row')}!=
                {k:v for k,v in claim.items() if k!='ref'}):
            raise ValueError('altered signal or measurement')
    readings=[row for row in d['evidence'].values() if row['source']=='metrics'
              and all(row[k]==signal[k] for k in ('asset','partition'))]
    if len(readings)!=1 or readings[0]!=d['evidence'][target['ref']]:
        raise ValueError('unverified target')
    if not any(t['tool']=='edges' and t['status'] in ('empty','retrieved') for t in d['trace']):
        raise ValueError('dependency observation missing')
    kind=signal['kind']
    legacy={'volume':{'volume'},'freshness':{'freshness'},
            'volume_or_freshness':{'volume','freshness'},'unspecified':{'volume','freshness'}}
    if kind in legacy:
        if not {'actual','expected','delay_minutes','sla_minutes'}<=target.keys():
            raise ValueError('missing delivery contract')
        required=symptoms(target)&legacy[kind]
    else:
        from metric_contract import KINDS, matches, breached
        if kind not in KINDS or not matches(signal,target):
            raise ValueError('missing matching metric contract')
        required={'metric'} if breached(target) else set()
    if required!=set(d['requested_symptoms']) or d['incident'] is not bool(required):
        raise ValueError('incorrect incident observation')
    supported=[h for h in d['hypotheses'] if h['verdict']=='supported']
    if d['status']=='false alarm':
        if recommendation['plans']:
            raise ValueError('unexpected clearance plan')
        if required or kind=='unspecified' or supported or d['confidence']!='high':
            raise ValueError('unsupported clearance')
        return
    if not required or not supported or d['status']!='diagnosed' or len(supported)!=len(recommendation['plans']):
        raise ValueError('incomplete plans')
    seen=set()
    for h,plan in zip(supported,recommendation['plans']):
        if target['ref'] not in h['refs'] or plan['applied'] is not False:
            raise ValueError('unbound proposal')
        for symptom in h['explained']:
            key=(h['asset'],h['run'],symptom)
            if key in seen:
                raise ValueError('competing explanations')
            seen.add(key)
        if d['confidence']=='high' and (h['basis']!='measured' or any(
                row['source']=='edges' and 'src_run' not in row
                for row in (d['evidence'][ref] for ref in h['refs']))):
            raise ValueError('conditional attribution requires confirmation')
        if not set(plan['blast_radius']['refs'])<=set(d['evidence']):
            raise ValueError('unsupported exposure')
        _,measured,threshold=check(d,h)
        check_prediction(h,plan,target,measured,threshold)
    if {k[-1] for k in seen}!=required:
        raise ValueError('unexplained symptoms')
