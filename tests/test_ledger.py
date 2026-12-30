import contextlib
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from lab import service
from lab.evidence import Journal, reconcile
from lab.ledger import classify, evidence_row, key, output, publish, read_output, replay, valid_body


class LedgerTest(unittest.TestCase):
    def test_fixture_and_recovery(self):
        for repair, expected in (
            (False, ["good", "invalid", "good", "good", "missing", "good"]),
            (True, ["good"] * 6),
        ):
            with TemporaryDirectory() as directory, contextlib.redirect_stdout(StringIO()):
                self.assertEqual(replay(Path(directory), repair), expected)

    def test_deadline_and_identity(self):
        record = output(0)
        for due, duration, step in ((0, 600, 1), (1_800_000_000, 10, 1/60)):
            for offset, result in ((-step, "early"), (0, "good"),
                                   (duration - step, "good"), (duration, "late")):
                with self.subTest(due=due, offset=offset):
                    self.assertEqual(classify(0, record, due + offset, due, due + duration), result)
        record["interval"] = key(1)
        self.assertEqual(classify(0, record, 25, 0, 600), "stale")
        self.assertEqual(classify(0, {}, None, 0, 600), "missing")
        for body in (b"101\n102\n102", b"101\n102\n103\n\n", b"101\r\n102\n103",
                     b"101\n102\n103\x00", b"101\n102", b"101\n102\n103\n104", b"\xff"):
            self.assertFalse(valid_body(body), body)
            self.assertEqual(classify(0, output(0) | {"body": body}, 25, 0, 600), "invalid")
        for body in (b"103\n101\n102\n", b"102\n103\n101"):
            self.assertTrue(valid_body(body))

    def test_publication_keeps_the_raw_report_separate(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            publish(root, 0, output(0))
            report = root / "0" / "report.txt"
            self.assertEqual(report.read_bytes(), b"101\n102\n103\n")
            self.assertNotIn("body", (report.parent / "receipt.json").read_text())
            report.write_bytes(b"101\r\n102\r\n103\r\n")
            self.assertEqual(classify(0, read_output(root, 0), 25, 0, 600), "invalid")

    def test_restart_reconcile_and_late_repair(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "reader.sqlite"
            journal = Journal(path)
            for i in (0, 1, 2, 3, 5):
                record = output(i)
                due = 1000 + i * 10
                result = classify(i, record, due + 1, due, due + 10)
                journal.save(evidence_row(i, record, due + 1, result), due + 10)
            self.assertNotIn(key(5), journal.closed(1059))
            journal = Journal(path)
            first = reconcile(journal.closed(1060), 6)
            self.assertEqual(first, reconcile(journal.closed(1060), 6))
            self.assertEqual(first["observed_good"], [4, 5])
            self.assertEqual(first["coverage"], [5, 6])
            self.assertEqual(first["good_bounds"], [[4, 6], [5, 6]])
            self.assertIsNone(first["rows"][4]["observed_utc"])

            journal.save(evidence_row(4, {}, None, "missing"), 1050)
            repair = output(4, True) | {"attempt": "4-2"}
            late = evidence_row(4, repair, 1050, classify(4, repair, 1050, 1040, 1050))
            self.assertEqual(late["body_verdict"], "valid")
            self.assertEqual(late["delivery_verdict"], "late")
            journal.save(late, 1050)
            proven = reconcile(journal.closed(1060), 6)
            self.assertEqual(proven["observed_good"], [4, 6])
            self.assertEqual(proven["coverage"], [6, 6])
            self.assertEqual(proven["good_bounds"], [[4, 6], [4, 6]])
            self.assertEqual(proven["rows"][4]["delivery_verdict"], "missing")

    def test_observer_finishing_read_at_cutoff_cannot_prove_delivery_or_miss(self):
        clock = SimpleNamespace(now=100, time=lambda: clock.now)

        def blocked_read(*args):
            clock.now = 102
            return output(0)

        journal, event = Mock(), Mock()
        with patch.multiple(service, time=clock, state=service.state.copy(),
                            journal=journal, event=event, read_output=blocked_read):
            service.observe(0, 100, 102)
        journal.save.assert_not_called()
        self.assertEqual(event.call_args.args[:3], ("check", "unknown", 0))
        self.assertIsNone(event.call_args.kwargs["observed_utc"])
