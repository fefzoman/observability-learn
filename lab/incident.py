"""Reveal one evidence plane at a time; these packets are fixtures, not recordings."""
import argparse
import json
from pathlib import Path

PACKETS = json.loads((Path(__file__).with_name("fixtures") / "packet.json").read_text())

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("packet", choices=PACKETS)
    parser.add_argument("plane")
    args = parser.parse_args()
    packet = PACKETS[args.packet]
    if args.plane not in packet:
        parser.error("available evidence: " + ", ".join(packet))
    print(json.dumps(packet[args.plane], indent=2))
