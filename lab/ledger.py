"""The contract shared by the offline experiment and the running reader."""
import argparse
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path

SCENARIO = json.loads(Path(__file__).with_name("scenario.json").read_text())
START = datetime.fromisoformat(os.environ.get("LOGICAL_START", SCENARIO["start"]).replace("Z", "+00:00"))
if START.tzinfo is None:
    raise ValueError("LOGICAL_START must include a UTC offset")
START = START.astimezone(timezone.utc)
INTERVAL = timedelta(minutes=10)
SOURCE = SCENARIO["source"]
RECORDS = "101\n102\n103\n"


def key(index):
    return (START + index * INTERVAL).isoformat().replace("+00:00", "Z")


def output(index, repair=False):
    fault = None if repair else SCENARIO["faults"].get(str(index))
    if fault == "missing":
        return None
    return {
        "source": SOURCE, "interval": key(index), "attempt": f"{index}-1",
        "body": "101\n102\n102\n" if fault == "duplicate" else RECORDS,
    }


def publish(root, index, record):
    staged = root / f"{index}.tmp"
    staged.mkdir()
    (staged / "report.txt").write_bytes(record["body"].encode("ascii"))
    receipt = {k: v for k, v in record.items() if k != "body"}
    (staged / "receipt.json").write_text(json.dumps(receipt), encoding="utf-8")
    # Rename on the same volume so the reader never sees a partially published pair.
    staged.rename(root / str(index))


def read_output(root, index):
    delivery = root / str(index)
    receipt = json.loads((delivery / "receipt.json").read_text(encoding="utf-8"))
    if not isinstance(receipt, dict):
        raise ValueError("invalid delivery receipt")
    return receipt | {"body": (delivery / "report.txt").read_bytes()}


def valid_body(body):
    if isinstance(body, str):
        body = body.encode("utf-8")
    return isinstance(body, bytes) and sorted(body.removesuffix(b"\n").split(b"\n")) == [
        b"101", b"102", b"103"]


def classify(index, record, observed, due, deadline):
    if observed is None:
        return "missing"
    if observed < due:
        return "early"
    if observed >= deadline:
        return "late"
    if record.get("source") != SOURCE or record.get("interval") != key(index):
        return "stale"
    if not valid_body(record.get("body")):
        return "invalid"
    return "good"


def evidence_row(index, record, observed, verdict):
    body = record.get("body")
    return {
        "schema_version": 1, "source": SOURCE, "scheduled_utc": key(index),
        "attempt_id": record.get("attempt") if isinstance(record.get("attempt"), str) else None,
        "observed_utc": datetime.fromtimestamp(observed, timezone.utc).isoformat().replace("+00:00", "Z")
        if observed is not None else None,
        "body_verdict": "unknown" if body is None else "valid" if valid_body(body) else "invalid",
        "delivery_verdict": verdict,
    }


def replay(root, repair=False):
    rows = []
    for i in range(SCENARIO["windows"]):
        record = output(i, repair)
        if record is not None:
            publish(root, i, record)
        try:
            received = read_output(root, i)
        except FileNotFoundError:
            received = {}
        elapsed = (180 if i == SCENARIO["delay_window"] else 25) if received else None
        due = i * INTERVAL.total_seconds()
        result = classify(i, received, due + elapsed if elapsed is not None else None,
                          due, due + INTERVAL.total_seconds())
        rows.append(result)
        print(f"{key(i)}  {received.get('attempt', '-'):>3}  {str(elapsed):>4}  {result}")
    print(f"{rows.count('good')}/{len(rows)} good")
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Replay an illustrative observation clock against real files.")
    parser.add_argument("directory", type=Path, help="existing empty directory dedicated to this run")
    parser.add_argument("--repair", action="store_true")
    args = parser.parse_args()
    if not args.directory.is_dir() or any(args.directory.iterdir()):
        parser.error("use an existing empty lab directory")
    replay(args.directory, args.repair)
