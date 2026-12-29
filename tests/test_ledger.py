import contextlib
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from lab.ledger import classify, key, output, publish, read_output, replay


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
        self.assertEqual(classify(0, record, 599, 600), "good")
        self.assertEqual(classify(0, record, 600, 600), "late")
        record["interval"] = key(1)
        self.assertEqual(classify(0, record, 25, 600), "stale")
        self.assertEqual(classify(0, {}, None, 600), "missing")
        for body in ("101\n102\n102", "101\n102\n103\n\n", "101\r\n102\n103"):
            self.assertEqual(classify(0, output(0) | {"body": body}, 25, 600), "invalid")

    def test_publication_keeps_the_raw_report_separate(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            publish(root, 0, output(0))
            report = root / "0" / "report.txt"
            self.assertEqual(report.read_bytes(), b"101\n102\n103\n")
            self.assertNotIn("body", (report.parent / "receipt.json").read_text())
            report.write_bytes(b"101\r\n102\r\n103\r\n")
            self.assertEqual(classify(0, read_output(root, 0), 25, 600), "invalid")
