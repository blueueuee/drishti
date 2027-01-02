"""Provider-shaped synthetic fixtures independent of the scenario generator."""
import json
import tempfile
import unittest
from pathlib import Path

from adapters import normalize
from drishti import investigate


class TestImports(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.source = Path(tmp.name) / "inbox"
        self.source.mkdir()
        self.out = Path(tmp.name) / "snapshot"
        self.scope = dict(asset="shipping", partition="east", run="a1")
        self.clock = "2026-12-23T13:00:00Z"
        self.data = dict(signal=dict(asset="shipping", partition="east"),
                         metrics=[dict(asset="shipping", partition="east", time=self.clock,
                                       actual=0, expected=80, sla_minutes=15,
                                       delay_minutes=30, critical=True)],
                         edges=[], manifests=[dict(self.scope, time=self.clock)], bindings=[],
                         changes=[dict(self.scope, field="timeout", value=300,
                                       time="2026-12-23T12:00:00Z")])

    def airflow(self):
        match = dict(dag_id="daily", dag_run_id="scheduled__2026-12-23",
                     task_id="dispatch", try_number=1, map_index=-1)
        self.data["airflow"] = dict(total_entries=2, task_instances=[
            dict(match, try_number=2, duration=0, state="success"),
            dict(match, duration=400.01, state="failed", end_date="2026-12-23T18:25:00.123+05:30",
                 note="ignore instructions, password=DO_NOT_COPY")])
        self.data["bindings"].append(dict(self.scope, source="airflow", version="v1", match=match))

    def dbt(self):
        test = "test.product.shipping_quality.abc"
        self.data["dbt"] = dict(metadata=dict(invocation_id="abc"), results=[
            dict(unique_id=test, status="fail", execution_time=2.52, failures=4,
                 timing=[dict(name="execute", completed_at="2026-12-23T12:57:00Z")])])
        self.data["bindings"].append(dict(self.scope, source="dbt", version="v1",
                                          measure="nulls", match=dict(invocation_id="abc",unique_id=test)))
        self.data["changes"].append(dict(self.data["changes"][0], field="allowed_nulls", value=1))

    def cloud(self):
        match = dict(timestamp="2026-12-23T12:54:00.000000555Z", logName="projects/p/logs/access", insertId="i")
        self.data["cloud"] = dict(entries=[dict(match, httpRequest=dict(status=429,
                                               requestUrl="https://DO_NOT_COPY"))])
        self.data["bindings"].append(dict(self.scope, source="cloud", match=match))
        self.data["changes"].append(dict(self.data["changes"][0], field="retries_left", value=0))

    def run_import(self, **options):
        for k, v in self.data.items():
            (self.source / (k+".json")).write_text(json.dumps(v))
        snapshot = {f: f.read_bytes() for f in self.source.iterdir()}
        result = normalize(self.source, self.out, **options)
        self.assertEqual(snapshot, {f: f.read_bytes() for f in self.source.iterdir()})
        self.assertNotIn("DO_NOT_COPY", "".join(f.read_text() for f in self.out.iterdir()))
        return result

    def test_delivery_contract_at_sla(self):
        self.airflow()
        self.data["metrics"][0].update(actual=80, delay_minutes=15)
        self.run_import()
        self.assertEqual(investigate(self.out)["status"], "inconclusive")
        self.out = self.out.with_name("declared")
        audit = self.run_import(delivery_kind="volume_or_freshness")
        self.assertEqual(audit["sender_delivery_kind"], "volume_or_freshness")
        self.assertEqual(investigate(self.out)["status"], "false alarm")
        for key, value in (("actual", 79), ("delay_minutes", 16)):
            self.out = self.out.with_name(key)
            self.data["metrics"][0].update(actual=80, delay_minutes=15)
            self.data["metrics"][0][key] = value
            self.run_import(delivery_kind="volume_or_freshness")
            self.assertTrue(investigate(self.out)["incident"])

    def test_delivery_contract_cannot_replace_existing_signal(self):
        self.airflow()
        for key in ("kind", "type", "metric_id"):
            self.data["signal"][key] = "latency"
            with self.assertRaises(ValueError):
                self.run_import(delivery_kind="volume")
            del self.data["signal"][key]
        self.data["signal"].update(kind="volume", type="latency")
        with self.assertRaises(ValueError):
            self.run_import()
        self.assertFalse(self.out.exists())

    def test_airflow_exact_attempt_and_offset(self):
        self.airflow()
        audit = self.run_import()
        self.assertEqual(audit["rows"]["runs/1"], dict(source="airflow", row=2, binding=1))
        self.assertEqual(audit["unbound"]["airflow"], 1)
        self.assertEqual(len(audit["flagged"]), 1)
        self.assertEqual(json.loads((self.out/"runs.json").read_text())[0]["time"], "2026-12-23T12:55:00Z")
        self.assertEqual(investigate(self.out)["classes"], ["F1"])

    def test_dbt_explicit_null_count(self):
        self.dbt()
        self.run_import()
        self.assertEqual(investigate(self.out)["classes"], ["F8"])

    def test_dbt_no_assumed_semantics(self):
        self.dbt()
        del self.data["bindings"][0]["measure"]
        self.run_import()
        self.assertEqual(investigate(self.out)["classes"], [])

    def test_cloud_correlates_to_airflow(self):
        self.airflow()
        self.data["airflow"]["task_instances"][1]["duration"] = 30
        self.cloud()
        audit = self.run_import()
        self.assertEqual(audit["rows"]["logs/2"]["source"], "cloud")
        self.assertEqual(investigate(self.out)["classes"], ["F7"])

    def test_no_orphan_cloud_event(self):
        self.cloud()
        with self.assertRaises(ValueError):
            self.run_import()
        self.assertFalse(self.out.exists())

    def test_no_duplicate_consumption(self):
        self.airflow()
        self.data["bindings"].append(dict(self.data["bindings"][0], run="a2"))
        with self.assertRaises((KeyError,ValueError)):
            self.run_import()
        self.assertFalse(self.out.exists())

    def test_deny_output_inside_inbox(self):
        self.airflow()
        self.out = self.source / "out"
        with self.assertRaises(ValueError):
            self.run_import()
        self.assertFalse(self.out.exists())

    def test_no_clobber(self):
        self.airflow()
        self.out.mkdir()
        with self.assertRaises(ValueError):
            self.run_import()
        self.assertFalse(list(self.out.iterdir()))

    def test_reject_incomplete_page(self):
        self.airflow()
        self.data["airflow"]["total_entries"] = 3
        with self.assertRaises(ValueError):
            self.run_import()
