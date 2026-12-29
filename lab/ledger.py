"""The contract shared by the offline experiment and the running reader."""
import argparse
from datetime import datetime, timedelta
import json
import os
from pathlib import Path

SCENARIO = json.loads(Path(__file__).with_name("scenario.json").read_text())
START = datetime.fromisoformat(os.environ.get("LOGICAL_START", SCENARIO["start"]).replace("Z", "+00:00"))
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
    return receipt | {"body": (delivery / "report.txt").read_bytes().decode("ascii")}


def classify(index, record, observed, deadline):
    if observed is None:
        return "missing"
    if observed >= deadline:
        return "late"
    if record.get("source") != SOURCE or record.get("interval") != key(index):
        return "stale"
    if sorted(record.get("body", "").removesuffix("\n").split("\n")) != ["101", "102", "103"]:
        return "invalid"
    return "good"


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
        result = classify(i, received, elapsed, INTERVAL.total_seconds())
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
