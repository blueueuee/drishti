"""Bounded Ollama planning. Only the engine chooses scope and checks verdicts.

Model inputs describe public rule definitions, alert categories and presence of
measurements. No raw identifiers, records, numerical samples or notes go out.
A response can reorder available reads on a single attempt. It cannot change
read permissions, create a rule, skip verification or request a tool by URL.
"""
import http.client
import json
import re
import time
import socket
from threading import Timer

from causal import unique_keys
from metric_contract import KINDS as METRIC_KINDS
from privacy import mask_identifier

SETTINGS = {'temperature': 0, 'seed': 41, 'num_predict': 96}
KINDS = frozenset(('volume', 'freshness', 'volume_or_freshness', *METRIC_KINDS))
CATEGORIES = ('Join', 'Filter', 'Time conversion', 'Retry', 'Type conversion', 'Access', 'Schema')
MAX_CALLS = 2
PLANNING_SECONDS = 12
MAX_RESPONSE = 65536
PLAN_PROMPT = (
    'Select the next read to distinguish explanations for the alert. '
    'Use the available evidence, remaining budget and context categories. '
    'Choose one offered source and the single best hypothesis ID under that source. '
    'Prefer a source and ID matching effect_candidates when available. '
    'These are leads to verify. Otherwise use observed fields and relevant context. '
    'Use "unclassified" to investigate a mechanism outside the rule catalog. '
    'Return exactly a JSON object with keys "source" (string) and "rules" '
    '(array of hypothesis IDs). No other keys or instructions. '
)
PROMPT = ('Select up to three competing hypotheses to test. Return JSON with only a '
          '"rules" array of available rule IDs. These are leads only. ')


def _categories(notes):
    return [name for name in CATEGORIES if any(n.startswith(name) for n in notes)]


def _shutdown(sock):
    # HTTP read timeouts apply to each receive. A trickling response must not
    # extend the local planning deadline indefinitely.
    try:
        sock.shutdown(socket.SHUT_RDWR)
    except OSError:
        pass


def _selection_schema(menu):
    """Constrain generation to a single linked source and hypothesis pair."""
    return {'anyOf': [
        {'type': 'object', 'additionalProperties': False,
         'required': ['source', 'rules'],
         'properties': {
             'source': {'type': 'string', 'enum': [source]},
             'rules': {'type': 'array', 'minItems': 1, 'maxItems': 1,
                       'items': {'type': 'string', 'enum': sorted(options)}}}}
        for source, options in sorted(menu.items())]}


def warm_model(model):
    """Load weights without sending evidence or spending an investigation call."""
    if not _valid_model(model):
        return False
    result, _ = _request(model, '', 45)
    return result is not None


def _request(model, prompt, timeout, *, menu=None):
    """Return parsed selection and a redacted receipt, never raw model output."""
    receipt = dict(prompt=prompt, options=dict(SETTINGS), tokens=None)
    start = time.monotonic()
    conn = http.client.HTTPConnection('127.0.0.1', 11434, timeout=timeout)
    timer = None
    try:
        body = dict(model=model, prompt=prompt, stream=False, format='json', options=SETTINGS)
        if not prompt:
            body = dict(model=model, prompt='', stream=False, keep_alive='10m')
        if menu:
            body.update(think=False, format=_selection_schema(menu))
            receipt.update(think=False, format=body['format'])
        conn.request('POST', '/api/generate', json.dumps(body), {'Content-Type': 'application/json'})
        if conn.sock is not None:
            timer = Timer(max(0, timeout - (time.monotonic() - start)), _shutdown, args=(conn.sock,))
            timer.daemon = True
            timer.start()
        response = conn.getresponse()
        if response.status != 200:
            receipt['failure'] = 'local HTTP error'
            return None, receipt
        payload = response.read(MAX_RESPONSE + 1)
        if len(payload) > MAX_RESPONSE:
            receipt['failure'] = 'response too large'
            return None, receipt
        output = json.loads(payload, object_pairs_hook=unique_keys)
        if not prompt:
            if (output.get('done') is True and output.get('done_reason') == 'load'
                    and time.monotonic() - start <= timeout):
                return {}, receipt
            receipt['failure'] = 'model load unconfirmed'
            return None, receipt
        counts = [output.get('prompt_eval_count'), output.get('eval_count')]
        if all(type(n) is int and 0 <= n <= 10**8 for n in counts):
            receipt.update(input_tokens=counts[0], output_tokens=counts[1], tokens=sum(counts))
        if output.get('done') is False or output.get('done_reason') == 'length':
            receipt['failure'] = 'incomplete generation'
            return None, receipt
        selection = json.loads(output['response'], object_pairs_hook=unique_keys)
        if time.monotonic() - start > timeout or type(selection) is not dict:
            receipt['failure'] = 'deadline or invalid response'
            return None, receipt
        return selection, receipt
    except (OSError, http.client.HTTPException):
        receipt['failure'] = 'timeout' if time.monotonic() - start >= timeout else 'connection error'
        return None, receipt
    except (AttributeError, KeyError, ValueError, TypeError, RecursionError, OverflowError):
        receipt['failure'] = 'invalid response'
        return None, receipt
    finally:
        if timer is not None:
            timer.cancel()
        conn.close()
        receipt['elapsed_ms'] = round((time.monotonic() - start) * 1000, 3)


def _valid_model(model):
    # Only an installed, local model tag is an admissible operator setting.
    # Block known cloud designators, URLs, traversal and common secrets.
    return (type(model) is str and 1 <= len(model) <= 90 and '..' not in model
            and not re.search(r'cloud|secret|bearer|password|token|AKIA|sk-|ghp_|github_pat_|AIza|xox[baprs]-|api[_-]?key|[0-9]{10}', model, re.I)
            and re.fullmatch(r'(?:[a-zA-Z0-9][a-zA-Z0-9_.-]*/)?[a-zA-Z0-9][a-zA-Z0-9_.-]*(?::[a-zA-Z0-9][a-zA-Z0-9_.-]*)?', model))


def _valid_rules(selected, allowed):
    return (type(selected) is list and 1 <= len(selected) <= 3
            and all(type(k) is str and k in allowed for k in selected)
            and len(set(selected)) == len(selected))


def _menu(available, values, rules, location, unfamiliar):
    """Bind each hypothesis to a permitted source with an outstanding check."""
    result = {source: {} for source in available}
    for code, (label, left, _, right, extra) in rules.items():
        fields = [left] + ([right] if isinstance(right, str) else []) + ([extra[0]] if extra else [])
        for source in available:
            if not any(location[field] == source and field not in values for field in fields):
                continue
            if source == 'changes' and not any(k in values and location[k] != 'changes' for k in fields):
                continue
            result[source][code] = label
    for source in available:
        if unfamiliar or source in ('logs', 'profiles'):
            result[source]['unclassified'] = 'Check for a failure outside the registered mechanisms'
    return {k: v for k, v in result.items() if v}


class PlanningSession:
    """One initial decision and one revision after observing the result."""
    def __init__(self, model, notes, symptoms, kind, deadline):
        self.model = model
        self.context = dict(
            kind=kind if kind in KINDS else 'other',
            symptoms=sorted(set(symptoms) & KINDS),
            context=_categories(notes),
        )
        self.deadline = min(deadline, time.monotonic() + PLANNING_SECONDS)
        self.enabled = bool(_valid_model(model))
        self.result = dict(mode='symbolic', calls=0, tokens=0, rounds=[], open_questions=[])
        if self.enabled:
            self.result.update(model_alias=mask_identifier(model))
        elif model:
            self.result['mode'] = 'invalid local model tag; symbolic fallback'

    def question(self, row, source, triggers, result_refs, selected):
        """Create a scoped, falsifiable lead. Never add it to verified causes."""
        target = self.context['kind']
        if target == 'other':
            target = 'reported'
        possibility, check = {
            'logs': ('an unmodeled runtime event', 'time-aligned execution events'),
            'profiles': ('a change in data properties', 'measured profile deviations'),
            'changes': ('a breached configuration limit', 'the applicable threshold and its unit'),
        }[source]
        self.result['open_questions'].append(dict(
            attempt_ref=row['ref'], trigger_refs=list(triggers), source=source,
            question=f'Could {possibility} explain the {target} alert for this attempt?',
            test=f'Compare {check} with the observed effect and selected lineage.',
            selected_by='local model' if selected else 'symbolic planner',
            refs=list(result_refs), status='Unverified lead',
        ))

    def select(self, row, values, ranking, rules, location, remaining, verified, unfamiliar, hints=()):
        if (not self.enabled or self.result['calls'] >= MAX_CALLS or remaining < 1
                or not verified or self.deadline - time.monotonic() < 0.1):
            return None
        # The model can explore competing mechanisms, but cannot displace a
        # decisive check with a weaker read after a measured predicate appears.
        decisive = [r['source'] for r in ranking if r['pairs']]
        sources = decisive or [r['source'] for r in ranking]
        menu = _menu(sources, values, rules, location, unfamiliar)
        if not menu:
            return None
        state = dict(self.context, status=row['status'], remaining_reads=remaining,
                     observed={k: 'single' if len(v) == 1 else 'conflicting'
                               for k, v in values.items() if k in location},
                     unfamiliar_observation=unfamiliar, sources=menu)
        # Only registered hypotheses go into the prompt. Numeric samples, free
        # text, identifiers and citation IDs remain local to the verifier.
        fields = {e['field'] for e in hints}
        if fields:
            state['effect_candidates'] = [
                [source, code] for source, options in sorted(menu.items())
                for code in sorted(options) if code in rules and rules[code][1] in fields]
        prompt = PLAN_PROMPT + json.dumps(state, sort_keys=True)
        timeout = min(8, self.deadline - time.monotonic())
        if timeout < 0.1:
            return None
        choice, receipt = _request(self.model, prompt, timeout, menu=menu)
        result = self.result
        result['calls'] += 1
        result['rounds'].append(receipt)
        if receipt['tokens'] is None or result['tokens'] is None:
            result['tokens'] = None
        else:
            result['tokens'] += receipt['tokens']
        if (not choice or set(choice) != {'source', 'rules'} or type(choice['source']) is not str
                or choice['source'] not in menu or not _valid_rules(choice['rules'], menu[choice['source']])
                or len(choice['rules']) != 1):
            receipt.setdefault('failure', 'invalid source or rule')
            receipt['status'] = 'unavailable or invalid selection'
            self.enabled = False
            result['mode'] = 'local planning unavailable; symbolic fallback'
            return None
        receipt.update(source=choice['source'], rules=choice['rules'], status='selected')
        result['mode'] = 'local planning with symbolic verification'
        return receipt


def _suggestion(d, rule, labels, scope=None):
    matches = [h for h in d['hypotheses']
               if h.get('rule', 'unclassified') == rule and
               (scope is None or (h['asset'], h['run']) == scope)]
    return dict(rule=rule, hypothesis=labels.get(rule, 'Unclassified failure'),
                checks=[dict(asset=h['asset'], run=h['run'], verdict=h['verdict'],
                             refs=h['refs']) for h in matches],
                status='Compared with retrieved evidence' if matches else 'Unverified')


def advise(d, model=None, notes=()):
    """Reconcile planning hypotheses with final evidence; never issue a change."""
    from drishti import RULES, LOCATION
    from intake import safe_notes
    result = dict(mode='symbolic', context_leads=safe_notes(notes), suggestions=[], calls=0, tokens=0)
    plan = d.get('planning')
    if plan and (plan['calls'] or not model):
        result.update(plan)
        labels = {code: rule[0] for code, rule in RULES.items()}
        for entry in d['trace']:
            for rule in entry.get('model_hypotheses', ()):
                scope = (entry['filters']['asset'], entry['filters']['run'])
                lead = _suggestion(d, rule, labels, scope)
                if lead not in result['suggestions']:
                    result['suggestions'].append(lead)
        return result
    # Explicit standalone comparison for callers of this legacy API.
    if not model:
        return result
    if not _valid_model(model):
        raise ValueError('model')
    observed = {r['field'] for r in d['evidence'].values() if r.get('field') in LOCATION}
    candidates = {code: rule[0] for code, rule in RULES.items()
                  if any(field in observed for field in rule[1:2] + rule[3:4])}
    context = dict(fields=sorted(observed), rules=candidates,
                   symptoms=sorted(set(d['requested_symptoms']) & KINDS), context=_categories(notes))
    choice, receipt = _request(model, PROMPT + json.dumps(context, sort_keys=True), 8)
    result.update(mode='local inference unavailable; symbolic fallback', model_alias=mask_identifier(model), calls=1, **receipt)
    if choice and set(choice) == {'rules'} and _valid_rules(choice['rules'], candidates):
        result.update(mode='local advisory only',
                      suggestions=[_suggestion(d, rule, candidates) for rule in choice['rules']])
    return result
