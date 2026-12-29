"""Small deterministic models; output is illustrative, not backend evidence."""
import argparse
from collections import Counter
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from lab.ledger import read_output, replay


def metrics(fault):
    samples = [90, 110, 4, 14] if fault else [90, 110, 114, 124]
    delta = sum(b - a if b >= a else b for a, b in zip(samples, samples[1:]))
    print(f"samples={samples}: last-first={samples[-1]-samples[0]}, reset-adjusted={delta}, mean={delta/30:.2f}/s")
    print("histogram buckets: <=0.1=5 <=0.5=18 <=1=20 +Inf=20; p95≈0.75s")


def cardinality(fault):
    labels = {(region, replica, outcome, bound, key if fault else "-")
              for region in range(2) for replica in range(4) for outcome in range(3)
              for bound in range(8) for key in range(60)}
    print(f"{len(labels)} distinct bucket series; keys are still available in structured events")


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


EXPERIMENTS = dict(metrics=metrics, cardinality=cardinality, budget=budget, cost=cost, logs=logs)

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("experiment", choices=EXPERIMENTS)
    parser.add_argument("--fault", action="store_true")
    args = parser.parse_args()
    EXPERIMENTS[args.experiment](args.fault)
