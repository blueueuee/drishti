"""Run an isolated parcel pipeline and return its observations.

SQLite performs the ingestion, profile queries, enrichment joins, quality gates
and report publication. A logical clock makes event order reproducible. Row
counts and validation outcomes come from execution. A failed gate archives
the batch and publishes an empty partition. The selected attempt therefore
owns a real output, even on failure. The diagnostic process never receives
the scenario selector or a database connection.

Try python pipeline.py fanout to inspect an export on stdout.
"""
import argparse
import json
import sqlite3
from contextlib import closing
from datetime import datetime, timedelta, timezone

SCENARIOS = ('healthy', 'schema', 'nulls', 'duplicate', 'fanout', 'dropped',
             'recovered', 'retry_failure')


def stamp(minute):
    epoch = datetime(2026, 12, 21, 8, tzinfo=timezone.utc)
    return (epoch + timedelta(minutes=minute)).strftime('%Y-%m-%dT%H:%M:%SZ')


def execute(scenario, *, size=60):
    """Inject at the source only. A retry replaces the dimension table."""
    if scenario not in SCENARIOS or type(size) is not int or not 4 <= size <= 10000:
        raise ValueError('Invalid scenario or size')
    with closing(sqlite3.connect(':memory:')) as db:
        db.execute('CREATE TABLE parcels(id INTEGER, zone INTEGER, weight INTEGER)')
        db.executemany('INSERT INTO parcels VALUES(?,?,?)',
                       ((i, i % 4, 10+i) for i in range(size)))
        if scenario == 'schema':
            db.execute('ALTER TABLE parcels RENAME COLUMN weight TO mass')
        if scenario == 'nulls':
            db.execute('UPDATE parcels SET weight=NULL WHERE zone=0')
        if scenario == 'duplicate':
            db.execute('UPDATE parcels SET id=1 WHERE id=0')

        def load_rates(change):
            db.execute('DROP TABLE IF EXISTS rates')
            db.execute('CREATE TABLE rates(zone INTEGER, fee INTEGER)')
            db.executemany('INSERT INTO rates VALUES(?,?)', [(i, i+1) for i in range(4)])
            if change == 'fanout':
                db.execute('INSERT INTO rates VALUES(0, 99)')
            if change == 'dropped':
                db.execute('DELETE FROM rates WHERE zone=0')

        changes = {'recovered': ('fanout', None),
                   'retry_failure': ('dropped', 'fanout')}.get(scenario, (scenario,))
        return _observe(db, size, load_rates, changes)


def _observe(db, expected, load_rates, changes):
    data = {key: [] for key in ('metrics', 'runs', 'manifests', 'logs', 'profiles',
                                'changes', 'effects', 'edges', 'code')}
    partition = 'p1'
    data['signal'] = dict(asset='report', partition=partition, kind='volume',
                          alerts=['delivery'], text='Check parcel count')
    selected = {}

    def count(table):
        # All table identifiers are internal constants or bounded attempt indices.
        return db.execute(f'SELECT COUNT(*) FROM {table}').fetchone()[0]

    def transfer(src, dst, run, minute):
        table, src_run = selected[src]
        data['edges'].append(dict(src=src, dst=dst, src_run=src_run, dst_run=run,
                                  consumed_at=stamp(minute), input_rows=count(table),
                                  expected_rows=expected))
        return table

    def publish(asset, run, source, gate, minute, profiles, contract, final):
        out = 'output_' + run
        scope = dict(asset=asset, partition=partition, run=run)
        for table, values, t in [('profiles', profiles, minute+1),
                                 ('changes', contract, minute)]:
            for field, value in values.items():
                data[table].append(dict(**scope, time=stamp(t), field=field, value=value))
        if gate:
            db.execute(f'CREATE TABLE archived_{run} AS SELECT * FROM {source}')
            db.execute(f'CREATE TABLE {out}(id INTEGER, zone INTEGER, weight INTEGER)')
            data['effects'].append(dict(**scope, time=stamp(minute+2), event='quarantine',
                                        field=gate, lost_rows=expected-count(out), delay_minutes=0))
        else:
            db.execute(f'CREATE TABLE {out} AS SELECT * FROM {source}')
        data['runs'].append(dict(**scope, status='failed' if gate else 'ok',
                                 time=stamp(minute+3), version='v1'))
        data['code'].append(dict(**scope, time=stamp(minute), version='v1', revision='build1'))
        if final:
            selected[asset] = out, run
            data['manifests'].append(dict(**scope, time=stamp(minute+4)))
            data['metrics'].append(dict(asset=asset, partition=partition,
                                        time=stamp(minute+5), actual=count(out), expected=expected,
                                        delay_minutes=0, sla_minutes=10, critical=asset=='report'))

    columns = {row[1] for row in db.execute('PRAGMA table_info(parcels)')}
    required = {'id', 'zone', 'weight'}
    profiles = {'matched_columns': len(required & columns)}
    contract = {'required_columns': len(required)}
    gate = 'matched_columns'
    if required <= columns:
        nulls, duplicates = db.execute(
            'SELECT COUNT(*)-COUNT(weight), COUNT(*)-COUNT(DISTINCT id) FROM parcels'
        ).fetchone()
        profiles.update(nulls=nulls, duplicates=duplicates)
        contract.update(allowed_nulls=0, allowed_duplicates=0)
        gate = 'nulls' if nulls else 'duplicates' if duplicates else None
    publish('ingest', 'i1', 'parcels', gate, 0, profiles, contract, True)

    for idx, change in enumerate(changes, 1):
        load_rates(change)
        run, minute = f't{idx}', 10*idx
        raw = transfer('ingest', 'transform', run, minute)
        db.execute(f'CREATE TABLE joined_{run} AS SELECT p.id,p.zone,p.weight,'
                   f'p.weight*r.fee AS price FROM {raw} p JOIN rates r ON p.zone=r.zone')
        before, after = count(raw), count('joined_'+run)
        gate = 'join_rows' if after > before else 'rows_after' if after < before else None
        publish('transform', run, 'joined_'+run, gate, minute,
                dict(join_rows=after, input_rows=before, rows_before=before, rows_after=after),
                dict(unique_required=1, preserve_rows=1), idx == len(changes))
    # A subsequent observation has a distinct cutoff from the initial failed publication.
    report_minute = 40 if len(changes)>1 else 30
    table = transfer('transform', 'report', 'r1', report_minute)
    db.execute(f'CREATE TABLE delivery AS SELECT id, zone, weight FROM {table}')
    publish('report', 'r1', 'delivery', None, report_minute, {}, {}, True)
    # Explicit attempt bindings let the consumer ignore transfers into discarded retries.
    return data


if __name__ == '__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('scenario', choices=SCENARIOS)
    cli.add_argument('--size', type=int, default=60)
    args = cli.parse_args()
    print(json.dumps(execute(args.scenario, size=args.size), indent=2))
