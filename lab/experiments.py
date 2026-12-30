"""Small deterministic models; output is illustrative, not backend evidence."""
import argparse
from collections import Counter
from datetime import datetime
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from lab.evidence import Journal, reconcile
from lab.ledger import SCENARIO, classify, evidence_row, key, output, read_output, replay


def metrics(fault):
    samples = [90, 110, 4, 14] if fault else [90, 110, 114, 124]
    delta = sum(b - a if b >= a else b for a, b in zip(samples, samples[1:]))
    print(f"samples={samples}: last-first={samples[-1]-samples[0]}, reset-adjusted={delta}, mean={delta/30:.2f}/s")
    print("histogram buckets: <=0.1=5 <=0.5=18 <=1=20 +Inf=20; p95≈0.75s")


def cardinality(fault):
    labels = {(region, replica, outcome, bound, key if fault else "-")
              for region in range(2) for replica in range(4) for outcome in range(3)
              for bound in range(8) for key in range(60)}
    print(f"{len(labels)} distinct bucket series; {len(labels) * 10 // 8} including count and sum; keys remain in events")


def budget(fault):
    bad = 22 if fault else 21
    print(f"{4320-bad}/4320 good; bad={bad}; burn={bad/4320/.005:.4f}x; meets={bad <= 21}")


def cost(fault):
    events = [{"key": n, "duration_ms": 1600 if n == 73 else 75} for n in range(100)]
    chosen = events[::10] if fault else [e for e in events if e["duration_ms"] > 1000 or e["key"] % 10 == 0]
    length = lambda rows: sum(len((json.dumps(row) + "\n").encode()) for row in rows)
    print(f"all={length(events)}B kept={length(chosen)}B slow_key_73={any(e['key'] == 73 for e in chosen)}")


def logs(fault):
    with TemporaryDirectory() as directory:
        path = Path(directory)
        replay(path, not fault)
        events = [read_output(path, int(p.name)) for p in sorted(path.iterdir())]
        counts = Counter(e["interval"] for e in events)
        print(f"worker event keys: {len(counts)}; never infer demand from this count")


def coverage(fault):
    with TemporaryDirectory() as directory:
        path = Path(directory) / "reader.sqlite"
        journal = Journal(path)
        start = datetime.fromisoformat(key(0).replace("Z", "+00:00")).timestamp()
        for i in range(SCENARIO["windows"]):
            if i == 4 and fault:
                journal = Journal(path)  # This slot has no observer; the schedule still exists.
                continue
            due = start + 600 * i
            record = output(i)
            stamp = due + 25 if record else None
            result = classify(i, record or {}, stamp, due, due + 600)
            journal.save(evidence_row(i, record or {}, stamp, result), due + 600)
        deadline = start + 3000
        repair = output(4, True) | {"attempt": "4-2"}
        late = evidence_row(4, repair, deadline, classify(4, repair, deadline, deadline - 600, deadline))
        if not fault:
            journal.save(late, deadline)
        print("late repair:", json.dumps(late))
        for _ in range(2):
            report = reconcile(journal.closed(start + 3600), SCENARIO["windows"])
            print(json.dumps({name: value for name, value in report.items() if name != "rows"}))


def resolution(fault):
    points = [0, 0, 1, 0, 0, 0]
    step = 3 if fault else 1
    print(f"instant sampling={points[::step]}; per-group maximum="
          f"{[max(points[i:i + step]) for i in range(0, len(points), step)]}; journal bad={sum(points)}")


EXPERIMENTS = dict(metrics=metrics, cardinality=cardinality, budget=budget, cost=cost, logs=logs,
                   coverage=coverage, resolution=resolution)

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("experiment", choices=EXPERIMENTS)
    parser.add_argument("--fault", action="store_true")
    args = parser.parse_args()
    EXPERIMENTS[args.experiment](args.fault)
