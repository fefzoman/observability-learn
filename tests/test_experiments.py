from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import sqlite3
import unittest

from lab import database, experiments, incident
from lab.ledger import valid_body


class ExperimentTest(unittest.TestCase):
    def run_experiment(self, func, fault):
        with redirect_stdout(StringIO()) as output:
            func(fault)
        return output.getvalue()

    def test_bounded_labels_and_cost(self):
        self.assertIn("192 distinct", self.run_experiment(experiments.cardinality, False))
        self.assertIn("11520 distinct", self.run_experiment(experiments.cardinality, True))
        self.assertIn("slow_key_73=True", self.run_experiment(experiments.cost, False))
        self.assertIn("slow_key_73=False", self.run_experiment(experiments.cost, True))

    def test_budget_and_reset(self):
        self.assertIn("meets=True", self.run_experiment(experiments.budget, False))
        self.assertIn("meets=False", self.run_experiment(experiments.budget, True))
        self.assertIn("last-first=-76, reset-adjusted=34", self.run_experiment(experiments.metrics, True))

    def test_database_lock_and_replay(self):
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        db.executescript(database.SQL)
        self.assertEqual(db.execute("SELECT key, amount FROM deliveries ORDER BY key").fetchall(),
                         [(i, i) for i in range(1, 11)])
        self.assertEqual(db.execute("""SELECT key, amount FROM incoming
                                    GROUP BY key, amount HAVING count(*) = 2 ORDER BY key""").fetchall(),
                         [(2, 2), (4, 4), (8, 8)])
        self.assertEqual(db.execute("SELECT count(*) FROM incoming").fetchone(), (13,))
        fault = self.run_experiment(database.experiment, True)
        repair = self.run_experiment(database.experiment, False)
        self.assertIn("writer blocked", fault)
        self.assertIn("writer admitted", repair)
        for run in (fault, repair):
            self.assertIn("conflicting retry", run)
            self.assertIn("rows, total: (10, 55)", run)

    def test_sparse_and_coarse_observation(self):
        for fault, expected in ((True, [[4, 6], [5, 6]]), (False, [[4, 6], [4, 6]])):
            _, first, second = self.run_experiment(experiments.coverage, fault).splitlines()
            self.assertEqual(first, second)
            self.assertEqual(json.loads(first)["good_bounds"], expected)
        self.assertIn("instant sampling=[0, 0]; per-group maximum=[1, 0]; journal bad=1",
                      self.run_experiment(experiments.resolution, True))

    def test_incident_packet_joins_independent_evidence(self):
        packet = incident.PACKETS["B"]
        reader, worker = packet["logs"][1], packet["logs"][0]
        receipt = packet["receipt"]
        self.assertEqual(receipt["schema_version"], 1)
        self.assertEqual(set(receipt), {"schema_version", "source", "scheduled_utc", "attempt_id",
                                       "observed_utc", "body_verdict", "delivery_verdict"})
        for field in ("source", "scheduled_utc", "attempt_id"):
            self.assertEqual(receipt[field], reader[field])
            self.assertEqual(reader[field], worker[field])
        self.assertEqual(packet["trace"]["links_to_publish_trace"], worker["trace"])
        self.assertEqual(packet["trace"]["reader_trace"], reader["trace"])
        self.assertGreater(reader["ingested_utc"], reader["event_utc"])
        report = Path(incident.__file__).with_name("fixtures") / "report.txt"
        self.assertFalse(valid_body(report.read_bytes()))
        self.assertEqual([n["status"] for n in packet["notification"]], ["firing", "resolved"])
