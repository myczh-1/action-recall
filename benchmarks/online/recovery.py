"""Summarize recovery without treating skipped replays as successful recoveries."""

import csv, json, sys
from pathlib import Path

folder = Path(sys.argv[1])
config = json.loads((folder / "config.json").read_text())
assert config["suite"] == "recovery" and config["live"]
n = config["limit"] or 8
with (folder / "detail.csv").open() as f:
    rows = list(csv.DictReader(f))
assert len(rows) == 2 * n * config["rounds"]
out = csv.writer(sys.stdout)
out.writerow(
    [
        "arm",
        "i",
        "domain",
        "changed",
        "expected",
        "first_line",
        "passAll",
        "requests",
        "route",
        "rejected",
        "next",
        "input",
        "output",
        "hit",
        "write",
        "usd",
    ]
)
for row in rows:
    arm, i = row["arm"], int(row["i"])
    trace = json.loads((folder / arm / f"{i}-{arm}.json").read_text())["trace"]

    def tools(s):
        return "+".join(a["tool"] for a in s["actions"]) or "answer"

    rejects = [
        k
        for k in range(len(trace) - 1)
        if tools(trace[k]) == "memory_run"
        and "Unavailable. Use ordinary tools." in trace[k + 1]["feedback"]
    ]
    out.writerow(
        [
            arm,
            i,
            row["domain"],
            int(i % n >= 2),
            row["expected"],
            row["answer"].split(" / ")[0],
            row["passAll"],
            len(trace),
            " > ".join(map(tools, trace)),
            len(rejects),
            tools(trace[rejects[0] + 1]) if rejects else "",
            *[row[k] for k in ("inp", "out", "hit", "write", "usd")],
        ]
    )
