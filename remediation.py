"""Evidence-bound proposed changes. This module has no execution tools."""
import json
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
    observed=[r['time'] for r in scoped if r['source'] in ('logs','profiles') and r['field'] in fields]
    effects=[r for r in scoped if r['source']=='effects']
    for symptom,path in paths.items():
        if (not path or len(set(path))!=len(path) or path[0]!=h['asset']
                or path[-1]!=d['signal']['asset'] or symptom not in d['requested_symptoms']):
            raise ValueError('wrong endpoints')
        bindings,impact={},{}
        for asset in path:
            local=[r for r in rows if r.get('asset')==asset and r.get('partition')==h['partition']]
            attempts=[r for r in local if r['source']=='runs']
            metrics=[r for r in local if r['source']=='metrics']
            manifests=[r for r in local if r['source']=='manifests']
            if len(attempts)!=1 or len(metrics)!=1 or not manifests:
                raise ValueError('missing producer or metric')
            run,metric=attempts[0],metrics[0]
            if (any(m['run']!=run['run'] or not run['time']<=m['time']<=metric['time'] for m in manifests)
                    or symptom not in symptoms(metric)):
                raise ValueError('inconsistent producer or impact')
            if asset==h['asset']:
                origin=run
                if run['run']!=h['run'] or not observed or max(observed)>run['time']:
                    raise ValueError('measurement scope')
            impact[asset]=metric
            bindings[asset]=(max(m['time'] for m in manifests),run['time'],[],run['run'])
        issues=[]
        edges=eligible_edges([r for r in rows if r['source']=='edges'],bindings,impact,issues)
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
'F3': ('Restore one matching lookup record per key before the join.', 'Confirm the business key and authoritative tie-break rule. Inspect the actual SQL before editing.', 'Discarding legitimate matches can undercount shipments', 'One result per input key, no missing keys and no quarantine', 'Restore the verified transformation revision and retain the quarantined input.', 'Apply DISTINCT or disable uniqueness checks'),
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
    _,left,op,right,extra=RULES[rule]
    if not h['refs'] or not all(k in d['evidence'] for k in h['refs']):
        raise ValueError('dangling evidence')
    rows=[d['evidence'][k] for k in h['refs']]
    scoped=[r for r in rows if all(r.get(k)==h[k] for k in ('asset','partition','run'))]
    def value(field):
        if not isinstance(field,str):
            return field
        values={r['value'] for r in scoped if r['source']==LOCATION[field] and r['field']==field}
        if len(values)!=1:
            raise ValueError('ambiguous measurement')
        return values.pop()
    if (h['verdict']!='supported' or h['applicability']!='selected' or h['propagation']!='observed'
        or not h['explained'] or h['path'][0]!=h['asset'] or h['path'][-1]!=d['signal']['asset']
        or not {'runs','manifests'}<={r['source'] for r in scoped}
        or not op(value(left),value(right)) or extra and value(extra[0])!=extra[1]):
        raise ValueError('unsupported recommendation')
    fields=[f for f in (left,right,extra[0] if extra else None) if f in LOCATION and LOCATION[f]!='changes']
    check_paths(d,h,rows,scoped,fields)
    return scoped,value(left),value(right)


def proposal(d,h):
    rows,observed,limit=check(d,h)
    rule=h['rule']
    action,pre,risk,validation,undo,shortcut=PLAYBOOK[rule]
    revision=next((r['revision'] for r in rows if r['source']=='code'),None)
    target=d['detection'][0]
    tests=[validation,f"Reconcile {target['asset']} to {target['expected']} rows and delay at most {target['sla_minutes']} min. Compare keys and values before release."]
    prediction=None
    if rule=='F3':
        prediction=dict(type='Analytical projection only',observed_join_rows=observed,
            assumption='All input keys are unique and each has exactly one valid lookup match.',
            projected_join_rows=limit,excess_rows=observed-limit,
            rationale='One match per input gives one output per input. This cannot prove downstream recovery.')
    elif rule in ('F2','F3b','F9b'):
        prediction=dict(type='Necessary minimum only',observed=limit,minimum=observed,
                        required_increase=observed-limit,unit=RULES[rule][3],
                        assumption='The declared requirement stays fixed. Filling the gap alone does not prove recovery.')
    elif RULES[rule][2] is gt:
        prediction=dict(type='Necessary bound only',observed=observed,upper_bound=limit,
                        required_reduction=observed-limit,unit=RULES[rule][1],
                        assumption='The measured contract is unchanged. Meeting it alone does not prove recovery.')
    return dict(rule=rule,asset=h['asset'],run=h['run'],partition=h['partition'],revision=revision,
        action=action,why=h['mechanism'],basis=h['basis'],preconditions=pre,risks=[risk],
        impact=sorted({a for path in h['symptom_paths'].values() for a in path}),
        validation=tests,rollback=undo,refs=h['refs'],projection=prediction,
        alternatives=[dict(option=shortcut,verdict='Reject',reason=risk+'. Does not establish contract recovery.'),
                      dict(option='Defer and gather additional evidence',verdict='Prefer if preconditions are unmet',reason=pre)],
        applied=False)


def recommend(d):
    if d['status']=='false alarm':
        return dict(disposition='No change',reason='The reported contract was met. Monitor the next delivery.',plans=[])
    if d['status']!='diagnosed' or d['missing'] or d['unexplained_symptoms']:
        return dict(disposition='Investigate further',reason='Withhold changes until attribution is complete.',
                    missing=d['missing']+['Trace the unresolved '+s+' breach through a measured effect and downstream transfer.' for s in d['unexplained_symptoms']],plans=[])
    plans=[proposal(d,h) for h in d['hypotheses'] if h['verdict']=='supported']
    if not plans:
        raise ValueError('no supported cause')
    conditional=d['confidence']!='high'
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
    if d['status']=='false alarm':
        if len(d['detection'])!=1 or d['missing'] or d['incident'] is not False:
            raise ValueError('ambiguous clearance')
        target=d['detection'][0]
        metric=d['evidence'].get(target['ref'],{})
        kind=d['signal']['kind']
        relevant={'volume':{'volume'},'freshness':{'freshness'},'volume_or_freshness':{'volume','freshness'}}
        if (metric.get('source')!='metrics' or kind not in relevant or symptoms(metric)&relevant[kind]
                or any(metric.get(k)!=d['signal'][k] for k in ('asset','partition'))
                or any(target.get(k)!=v for k,v in metric.items() if k not in ('source','row'))):
            raise ValueError('unsupported clearance')
    if any(ref not in retrieved or ref not in d['evidence'] for h in d['hypotheses'] for ref in h['refs']):
        raise ValueError('unretrieved evidence')
    if json.dumps(recommendation,sort_keys=True)!=json.dumps(recommend(d),sort_keys=True):
        raise ValueError('proposal differs from verified rules')
