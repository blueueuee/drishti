"""Import scoped, offline provider exports into a fresh Drishti snapshot.

    python adapters.py inbox snapshot
    python drishti.py snapshot --out review

inbox/ requires signal.json, edges.json, metrics.json, manifests.json and
bindings.json. Add other typed tables (e.g. changes.json for the timeout or
retry limit) as needed. Supply a complete export of the selected attempts.
Selectors must match one raw row each. Unbound rows are ignored and counted.
Never infer a producing run, dependency, threshold or business impact here.

bindings.json is an array. Each binding specifies a normalized, pseudonymous
asset, partition and run plus source and exact match. Supply version for
Airflow and dbt. Use explicit map_index=-1 for an unmapped Airflow task.
Example binding objects (see test_adapters.py for runnable examples)

{"source":"airflow","asset":"load","partition":"p1","run":"a1","version":"v1",
 "match":{"dag_id":"daily","dag_run_id":"scheduled__x","task_id":"read",
          "try_number":1,"map_index":-1}}
{"source":"dbt","asset":"check","partition":"p1","run":"b1","version":"v1",
 "match":{"invocation_id":"id","unique_id":"test.project.check"},
 "measure":"nulls"}
{"source":"cloud","asset":"load","partition":"p1","run":"a1",
 "match":{"logName":"projects/p/logs/http","insertId":"request-9",
          "timestamp":"2026-01-01T10:00:00Z"}}

airflow.json accepts TaskInstanceCollection.task_instances or a list.
dbt.json accepts a run_results artifact. A test's failures count is mapped
to nulls ONLY if the operator attests measure=nulls for a not-null test whose
failure count equals the number of nulls. cloud.json accepts an entries list
or a JSON array of LogEntry. Bind one relevant request per attempt unless
multiple conflicting HTTP observations should remain unresolved. The chosen
run must exist independently. The importer does not execute provider code,
use credentials, forward free text, or infer mappings from error strings.

Timestamps are reduced to UTC seconds. Pre-screen identifiers for secrets
and personal information. Use trusted immutable files and a separate new
output directory. provenance.json preserves one-based input and binding row
numbers without copying raw IDs. Retain the originals separately for audit.
"""
import argparse
import json
import re
import shutil
from datetime import datetime, timezone
from pathlib import Path

from drishti import SCHEMA, identifier, sanitize
from privacy import check_aliases, mask_identifier

SELECTORS = {
    "airflow": ("dag_id", "dag_run_id", "task_id", "try_number", "map_index"),
    "dbt": ("invocation_id", "unique_id"),
    "cloud": ("logName", "insertId", "timestamp"),
}
SCOPE = ("asset", "partition", "run")


def require(condition):
    if not condition:
        raise ValueError("Invalid or ambiguous export mapping")


def unique_keys(pairs):
    result = dict(pairs)
    require(len(result) == len(pairs))
    return result


def load(root, name, optional=False):
    path = root / (name + ".json")
    require(not path.is_symlink())
    if optional and not path.exists():
        return []
    require(path.is_file() and path.stat().st_size <= 2_000_000)
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_keys)


def records(rows):
    require(isinstance(rows, list) and len(rows) <= 5000)
    require(all(isinstance(row, dict) for row in rows))
    return rows


def utc(value):
    require(isinstance(value, str) and re.fullmatch(
        r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,9})?(?:Z|[+-]\d{2}:\d{2})", value))
    stamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
    return stamp.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def key(source, row):
    values = []
    for field in SELECTORS[source]:
        val = row[field]
        if field in ("try_number", "map_index"):
            require(type(val) is int and val >= (1 if field == "try_number" else -1))
        else:
            require(type(val) is str and 0 < len(val) <= 2048)
        values.append(val)
    return tuple(values)


def index_export(source, raw):
    if source == "dbt":
        rows = records(raw["results"])
        invocation = raw["metadata"]["invocation_id"]
    elif isinstance(raw, dict):
        rows = records(raw["entries" if source == "cloud" else "task_instances"])
        require(not raw.get("nextPageToken"))
        require(raw.get("total_entries", len(rows)) == len(rows))
    else:
        rows = records(raw)
    index = {}
    for n, row in enumerate(rows, 1):
        if source == "dbt":
            row = dict(row, invocation_id=invocation)
        selector = key(source, row)
        require(selector not in index)
        index[selector] = (n, row)
    return index


def convert(source, binding, raw):
    scope = {k: identifier(binding[k]) for k in SCOPE}
    if source == "cloud":
        status = raw["httpRequest"]["status"]
        require(type(status) is int and 100 <= status <= 599)
        yield "logs", dict(scope, time=utc(raw["timestamp"]), field="http_status", value=status)
        return

    version = identifier(binding["version"])
    if source == "airflow":
        finished = utc(raw["end_date"])
        duration = raw.get("duration")
        status = {"success": "ok", "failed": "failed"}[raw["state"]]
    else:
        timings = records(raw["timing"])
        ends = [utc(t["completed_at"]) for t in timings if t["name"] == "execute"]
        require(len(ends) == 1)
        finished = ends[0]
        duration = raw.get("execution_time")
        status = {"success": "ok", "pass": "ok", "error": "failed", "fail": "failed"}[raw["status"]]
        if "measure" in binding:
            require(binding["measure"] == "nulls" and raw["unique_id"].startswith("test."))
            require(raw["status"] in ("fail", "pass") and type(raw["failures"]) is int)
            yield "profiles", dict(scope, time=finished, field="nulls", value=raw["failures"])
    yield "runs", dict(scope, version=version, time=finished, status=status)
    if duration is not None:
        yield "logs", dict(scope, time=finished, field="duration", value=duration)


DELIVERY_KINDS = ("volume", "freshness", "volume_or_freshness")


def normalize(source, destination, *, delivery_kind=None):
    """Validate all tables before creating the destination. Return the audit index."""
    root = Path(source).resolve(strict=True)
    require(not Path(destination).is_symlink())
    dest = Path(destination).resolve()
    require(root != dest and root not in dest.parents and not dest.exists())
    bindings = records(load(root, "bindings"))
    require(bindings)
    tables = {}
    audit = {"rows": {}, "unbound": {}, "flagged": []}

    aliases = {}

    def emit(name, row, origin, number, binding=None):
        clean = sanitize(name, row)
        check_aliases(aliases, row, clean)
        if name == "signal":
            tables[name] = clean
            position = 1
        else:
            target = tables.setdefault(name, [])
            target.append(clean)
            position = len(target)
            require(position <= 5000)
        audit["rows"][f"{name}/{position}"] = dict(source=origin, row=number, binding=binding)

    signal = load(root, "signal")
    if delivery_kind is not None:
        # Only a sender-confirmed contract may fill an absent declaration.
        require(delivery_kind in DELIVERY_KINDS and isinstance(signal, dict))
        require(not {"kind", "type", "metric_id"}.intersection(signal))
        signal = dict(signal, kind=delivery_kind)
        audit["sender_delivery_kind"] = delivery_kind
    emit("signal", signal, "signal", 1)
    for name in sorted(set(SCHEMA) - {"signal"}):
        required = name in ("metrics", "edges", "manifests")
        rows = records(load(root, name, optional=not required))
        if name not in ("history", "code", "effects") or rows or (root / (name + ".json")).exists():
            tables[name] = []
        for n, row in enumerate(rows, 1):
            emit(name, row, name, n)

    indices = {}
    for i, b in enumerate(bindings, 1):
        provider = b["source"]
        require(provider in SELECTORS and set(b["match"]) == set(SELECTORS[provider]))
        allowed = {*SCOPE, "source", "match"}
        if provider != "cloud":
            allowed.add("version")
        if provider == "dbt":
            allowed.add("measure")
        require(set(b) <= allowed)
        if provider not in indices:
            indices[provider] = index_export(provider, load(root, provider))
        number, raw = indices[provider].pop(key(provider, b["match"]))
        if re.search(r"ignore|instruction|password|secret|token|deploy|delete|override|@", json.dumps(raw), re.I):
            audit["flagged"].append(dict(source=provider, row=number))
        for name, row in convert(provider, b, raw):
            emit(name, row, provider, number, i)
    audit["unbound"] = {k: len(v) for k, v in indices.items()}
    runs = {tuple(row[k] for k in SCOPE) for row in tables["runs"]}
    require(len(runs) == len(tables["runs"]))
    for b in bindings:
        require(tuple(mask_identifier(b[k]) for k in SCOPE) in runs)
    payloads = {}
    for name, content in {**tables, "provenance": audit}.items():
        data = (json.dumps(content, indent=2, allow_nan=False) + "\n").encode()
        require(len(data) <= 2_000_000)
        payloads[name] = data
    dest.mkdir(mode=0o700)
    try:
        for name, data in payloads.items():
            with (dest / (name + ".json")).open("xb") as stream:
                stream.write(data)
    except BaseException:
        shutil.rmtree(dest)
        raise
    return audit


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Import scoped telemetry into a new offline snapshot")
    parser.add_argument("source")
    parser.add_argument("destination")
    parser.add_argument("--delivery-kind", choices=DELIVERY_KINDS,
                        help="Sender-confirmed delivery contract for a signal without kind, type or metric_id")
    args = parser.parse_args()
    try:
        audit = normalize(args.source, args.destination, delivery_kind=args.delivery_kind)
    except (OSError, KeyError, TypeError, ValueError, RecursionError, OverflowError):
        parser.exit(1, "Rejected export. Check bindings, typed context, and output directory.\n")
    print(len(audit["rows"]), "normalized records,", len(audit["flagged"]), "flagged inputs")
