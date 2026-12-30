"""Independent, first-write-wins reader evidence for one disposable run."""
import argparse
from collections import Counter
from contextlib import closing
import json
from pathlib import Path
import sqlite3

from lab.ledger import SCENARIO, SOURCE, evidence_row, key


class Journal:
    def __init__(self, path):
        self.path = path
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS evidence (
                source TEXT NOT NULL, scheduled_utc TEXT NOT NULL,
                deadline REAL NOT NULL, payload TEXT NOT NULL,
                PRIMARY KEY (source, scheduled_utc))""")

    def save(self, row, deadline):
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("""INSERT INTO evidence VALUES (?, ?, ?, ?)
                          ON CONFLICT (source, scheduled_utc) DO NOTHING""",
                       (row["source"], row["scheduled_utc"], deadline, json.dumps(row)))

    def closed(self, now):
        with closing(sqlite3.connect(self.path)) as db:
            return {scheduled: json.loads(payload) for scheduled, payload in db.execute(
                "SELECT scheduled_utc, payload FROM evidence WHERE source = ? AND deadline <= ?",
                (SOURCE, now))}


def reconcile(closed, count):
    rows = [closed.get(key(i), evidence_row(i, {}, None, "unknown")) for i in range(count)]
    totals = Counter(row["delivery_verdict"] for row in rows)
    good, unknown = totals["good"], totals["unknown"]
    return {"observed_good": [good, count - unknown], "coverage": [count - unknown, count],
            "good_bounds": [[good, count], [good + unknown, count]], "rows": rows}


if __name__ == "__main__":
    from time import time

    parser = argparse.ArgumentParser(description="Reconcile a completed run against its schedule.")
    parser.add_argument("journal", type=Path)
    parser.add_argument("--count", type=int, default=SCENARIO["windows"])
    args = parser.parse_args()
    if not args.journal.is_file() or args.count < 1:
        parser.error("supply an existing journal and a positive window count")
    print(json.dumps(reconcile(Journal(args.journal).closed(time()), args.count), indent=2))
