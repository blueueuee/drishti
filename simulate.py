"""Create deterministic offline snapshots of a three-stage reporting pipeline.

Run only for fixture creation. This is separate from investigation. In each
snapshot the manifest records which attempts were selected for the partition.
Metrics count published rows at the observation cutoff. Failed validations
quarantine the batch. A healthy downstream process can still emit zero rows.
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ASSETS = ("ingest", "transform", "report")
PARTITION = "p1"
# A tuple describes an asset and its measured log, profile and policy values.
SQL = ("transform", {}, {"join_rows": 135, "input_rows": 100}, {"unique_required": 1})
QUALITY = ("transform", {}, {"nulls": 35}, {"allowed_nulls": 2})
AUTH = ("ingest", {"denied": 3}, {}, {"expired": 1})
API = ("ingest", {"http_status": 429}, {}, {"retries_left": 0})
CASES = {
    "01": [("ingest", {"duration": 1320}, {}, {"timeout": 900})],
    "02": [("transform", {}, {"matched_columns": 7}, {"required_columns": 8})],
    "03": [SQL],
    "04": [("ingest", {"service_errors": 5}, {"health_ok": 0}, {})],
    "05": [AUTH],
    "06": [("transform", {"memory_peak": 5184}, {}, {"memory_limit": 4096})],
    "07": [API],
    "08": [QUALITY],
    "09": [("report", {"exceptions": 2}, {}, {"version_changed": 1})],
    "10": [],
    "11": [SQL, QUALITY],
    "12": [SQL, QUALITY],
    "13": [AUTH, ("transform", {"http_status": 429}, {}, {"retries_left": 0})],
    "14": [("transform", {"lease_losses": 3}, {}, {"lease_seconds": 15})],
}


def stamp(minute):
    return f"2026-12-18T{8 + minute // 60:02}:{minute % 60:02}:00Z"


def snapshot(faults, missing_selection=False):
    data = {k: [] for k in ("metrics", "runs", "manifests", "logs", "profiles", "changes")}
    data["signal"] = dict(asset="report", partition=PARTITION, kind="volume",
                          text="Check the published parcel count", alerts=["a", "a"])
    failing = {f[0] for f in faults}
    # Compound case: report needs both the raw control totals and transformed
    # rows. A cached input allows transform to attempt its own API lookup.
    dual = len(failing) > 1
    data["edges"] = [
        dict(src="ingest", dst="transform", affected="ingest" in failing and not dual),
        dict(src="transform", dst="report", affected=bool({"ingest", "transform"} & failing)),
    ]
    if dual:
        data["edges"].append(dict(src="ingest", dst="report", affected=True))

    affected = False
    for index, asset in enumerate(ASSETS):
        base = dict(asset=asset, partition=PARTITION)
        minute = 30 * (index + 1)
        attempts = [f[1:] for f in faults if f[0] == asset] or [({}, {}, {})]
        for i, (logs, profiles, changes) in enumerate(attempts):
            context = dict(**base, run=asset[0] + str(i + 1))
            finish = minute + 3 * i
            data["runs"].append(dict(**context, time=stamp(finish),
                                     status="failed" if asset in failing else "ok",
                                     version="v2" if changes.get("version_changed") else "v1"))
            for table, values, when in [("changes", changes, minute - 26),
                                        ("profiles", profiles, finish - 2),
                                        ("logs", logs, finish - 1)]:
                for field, value in values.items():
                    data[table].append(dict(**context, time=stamp(when), field=field, value=value))
            if i == 0 and not (missing_selection and asset == "transform"):
                data["manifests"].append(dict(**context, time=stamp(minute + 4)))
        affected = affected or asset in failing
        data["metrics"].append(dict(**base, time=stamp(minute + 5),
                                    actual=0 if affected else 100, expected=100,
                                    sla_minutes=10, delay_minutes=20 if affected else 2,
                                    critical=asset == "report"))
    return data


def generate(root):
    for number, faults in CASES.items():
        folder = root / number
        folder.mkdir(parents=True, exist_ok=True)
        tables = snapshot(faults, number == "11")
        if number == "09":
            tables["effects"]=[dict(asset="report",partition=PARTITION,run="r1",
                time=stamp(90),event="blocked",field="exceptions",lost_rows=100,delay_minutes=20)]
        if number in ("03", "09", "11", "12"):
            component = "report" if number == "09" else "transform"
            tables["code"] = [
                dict(asset=row["asset"], partition=row["partition"], run=row["run"],
                     time=stamp(5), version=row["version"], revision="rev-" + row["version"])
                for row in tables["runs"] if row["asset"] == component
            ]
        if number in ("11", "12", "14"):
            # Unrelated past incident. Historical similarity is insufficient for attribution.
            tables["history"] = [dict(asset="transform", time="2026-12-17T07:00:00Z", code="F6")]
        for name, values in tables.items():
            (folder / (name + ".json")).write_text(
                json.dumps(values, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    generate(HERE / "samples")
