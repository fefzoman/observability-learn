from contextlib import redirect_stdout
from io import StringIO
import unittest

from lab import database, experiments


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
        fault = self.run_experiment(database.experiment, True)
        repair = self.run_experiment(database.experiment, False)
        self.assertIn("writer blocked", fault)
        self.assertIn("writer admitted", repair)
        for run in (fault, repair):
            self.assertIn("conflicting retry", run)
            self.assertIn("rows, total: (10, 55)", run)
