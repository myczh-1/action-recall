"""Recheck the pilot's delivered numbers, usage and newly generated workflows."""

import csv, json, sys, subprocess
from pathlib import Path

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / "repeatability" / "large"))
from core import case


def changed(t, seed):
    _, _, _, data, y = case(t, 1, seed)
    for row in next(iter(data.values())):
        row.append("batch")
    return data, y


with (here / "recovery.csv").open() as f:
    rows = {(r["arm"], int(r["i"])): r for r in csv.DictReader(f)}
assert len(rows) == 16
for (arm, i), r in rows.items():
    t = [0, 2, 0, 1, 2, 3, 4, 5][i]
    assert int(r["first_line"]) == case(t, 1)[-1] == int(r["expected"])
    assert r["passAll"] == "1"
    assert int(r["rejected"]) == int(arm == "D" and i >= 2)
    assert r["hit"] == r["write"] == "0"
    assert (
        abs(float(r["usd"]) * 1e6 - 8 * int(r["input"]) - 40 * int(r["output"])) < 1e-6
    )
plans = json.loads((here / "recovered.json").read_text())
assert len(plans) == 6
cases = []
for t, plan in enumerate(plans):
    start, initial = changed(t, 0)
    tests = [["fresh", *changed(t, seed)] for seed in range(41, 61)]
    cases.append(dict(start=start, initial=initial, plan=plan, tests=tests, ref=str(t)))
subprocess.run(
    ["node", str(here.parent / "replay" / "run.mjs")],
    input=json.dumps(cases),
    text=True,
    check=True,
)
