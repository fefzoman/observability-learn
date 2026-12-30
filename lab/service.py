"""Disposable delivery worker, independent reader/exporter and local receiver."""
from collections import Counter
from contextlib import contextmanager, nullcontext
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
from threading import Lock, Thread
import time

from lab.evidence import Journal
from lab.ledger import SCENARIO, SOURCE, classify, evidence_row, key, output, publish, read_output

ROOT = Path(os.getenv("LAB_DATA", "/data"))
LOGS = Path(os.getenv("LAB_LOGS", "/logs"))
EVIDENCE = Path(os.getenv("LAB_EVIDENCE", "/evidence"))
ROLE = os.getenv("ROLE", "worker")
REPAIR = os.getenv("REPAIR") == "1"
PERIOD = int(os.getenv("WINDOW_SECONDS", "600"))
COUNT = int(os.getenv("WINDOW_COUNT", "0"))
EPOCH = float(os.getenv("RUN_START") or datetime.fromisoformat(key(0)).timestamp())
BUCKETS = (0.1, 0.5, 1, 2, 5, float("inf"))
RESULTS = ("good", "invalid", "missing", "stale", "late")
buckets = Counter({bound: 0 for bound in BUCKETS})
state = {"attempts": 0, "busy": 0, "sum": 0., "tick": 0}
lock = Lock()
tracer = None
journal = None


def event(stage, result, index=None, **details):
    data = dict(ts=datetime.now(timezone.utc).isoformat(), source=SOURCE,
                component=ROLE, stage=stage, result=result) | details
    if index is not None:
        data.update(interval=key(index), attempt=data.get("attempt") or f"{index}-1")
    line = json.dumps(data)
    print(line, flush=True)
    if ROLE in ("worker", "reader"):
        with (LOGS / f"{ROLE}.ndjson").open("a", encoding="utf-8") as stream:
            stream.write(line + "\n")


def enable_tracing():
    from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
    from opentelemetry.sdk.resources import Resource
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import BatchSpanProcessor

    provider = TracerProvider(resource=Resource.create({"service.name": f"delivery-{ROLE}"}))
    provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter(timeout=2)))
    return provider.get_tracer("delivery")


def span(name, **kwargs):
    return tracer.start_as_current_span(name, **kwargs) if tracer else nullcontext()


@contextmanager
def reader_span(record):
    if not tracer:
        yield None
        return
    from opentelemetry import propagate, trace
    context = record.get("context")
    carrier = {k: v for k, v in context.items() if isinstance(v, str)} if isinstance(context, dict) else {}
    parent = trace.get_current_span(propagate.extract(carrier)).get_span_context()
    links = [trace.Link(parent)] if parent.is_valid else []
    with span("reader.check", links=links) as current:
        yield current


def wait_until(deadline, heartbeat=False):
    while (remaining := deadline - time.time()) > 0:
        if heartbeat:
            with lock:
                state["tick"] = time.time()
        time.sleep(min(0.25, remaining))


def produce(index):
    start = time.monotonic()
    with lock:
        state["busy"] = 1
        state["attempts"] += 1
    with span("delivery", attributes={"delivery.interval": key(index)}) as root:
        with span("queue.wait"):
            time.sleep(min(2, PERIOD / 3) if index == SCENARIO["delay_window"] else 0.06)
        with span("publish") as publishing:
            record = output(index, REPAIR)
            if record is not None:
                if publishing:
                    from opentelemetry import propagate
                    record["context"] = {}
                    propagate.inject(record["context"])
                publish(ROOT, index, record)
            trace_id = format(root.get_span_context().trace_id, "032x") if root else None
            event("publish", "written" if record else "skipped", index, trace_id=trace_id)
    elapsed = time.monotonic() - start
    with lock:
        for bound in BUCKETS:
            buckets[bound] += elapsed <= bound
        state["sum"] += elapsed
        state["busy"] = 0


def observe(index, due, deadline):
    observed, record = None, {}
    last_poll, covered = due, True
    while time.time() < deadline:
        poll = time.time()
        covered &= poll - last_poll <= 1
        last_poll = poll
        with lock:
            state["tick"] = time.time()
        try:
            candidate, stamp = read_output(ROOT, index), time.time()
            if not due <= stamp < deadline:
                continue
            record, observed = candidate, stamp
            if classify(index, record, observed, due, deadline) == "good":
                journal.save(evidence_row(index, record, observed, "good"), deadline)
                wait_until(deadline, heartbeat=True)
                break
        except FileNotFoundError:
            pass
        except (UnicodeError, ValueError):
            stamp = time.time()
            if due <= stamp < deadline:
                record, observed = {}, stamp
        wait_until(min(deadline, time.time() + .25), heartbeat=True)
    result = classify(index, record, observed, due, deadline)
    # shortcut: 1s poll continuity assumes a local clock and volume, use a durable probe in production
    if result != "good" and (not covered or deadline - last_poll > 1):
        result = "unknown"
    row = evidence_row(index, record, observed, result)
    if result != "unknown":
        journal.save(row, deadline)
    with reader_span(record) as current:
        trace_id = format(current.get_span_context().trace_id, "032x") if current else None
        event("check", result, index, attempt=record.get("attempt") or "-",
              observed_at=observed, deadline=deadline, trace_id=trace_id, **row)
    with lock:
        state["tick"] = time.time()


def schedule():
    # Do not backfill deadlines missed while the observer was offline.
    index = max(0, int((time.time() - EPOCH) // PERIOD) + 1)
    while not COUNT or index < COUNT:
        due = EPOCH + index * PERIOD
        wait_until(due, heartbeat=ROLE == "reader")
        if ROLE == "reader":
            observe(index, due, due + PERIOD)
        else:
            produce(index)
        index += 1
    if ROLE == "reader":
        wait_until(float("inf"), heartbeat=True)


def metrics():
    if ROLE == "reader":
        now = time.time()
        closed = journal.closed(now)
        counts = Counter(row["delivery_verdict"] for row in closed.values())
        last_good = max((datetime.fromisoformat(row["observed_utc"].replace("Z", "+00:00")).timestamp()
                         for row in closed.values() if row["delivery_verdict"] == "good"), default=0)
        completed = max(0, int((now - EPOCH) // PERIOD))
        if COUNT:
            completed = min(COUNT, completed)
        latest = closed.get(key(completed - 1)) if completed else None
        return "\n".join([
            "# TYPE delivery_windows_total counter",
            *(f'delivery_windows_total{{source="{SOURCE}",result="{name}"}} {counts[name]}'
              for name in RESULTS),
            f'delivery_reader_heartbeat_seconds{{source="{SOURCE}"}} {state["tick"]}',
            f'delivery_last_good_timestamp_seconds{{source="{SOURCE}"}} {last_good}',
            *([f'delivery_last_window_bad{{source="{SOURCE}"}} {int(latest["delivery_verdict"] != "good")}']
              if latest else []),
        ]) + "\n"
    with lock:
        return "\n".join([
            "# TYPE delivery_attempts_total counter",
            f'delivery_attempts_total{{source="{SOURCE}"}} {state["attempts"]}',
            f'delivery_worker_busy {state["busy"]}',
            "# TYPE delivery_attempt_duration_seconds histogram",
            *(f'delivery_attempt_duration_seconds_bucket{{le="{bound if bound != float("inf") else "+Inf"}"}} {buckets[bound]}'
              for bound in BUCKETS),
            f'delivery_attempt_duration_seconds_count {buckets[float("inf")]}',
            f'delivery_attempt_duration_seconds_sum {state["sum"]}',
        ]) + "\n"


class Handler(BaseHTTPRequestHandler):
    def reply(self, status, body, kind="text/plain; version=0.0.4"):
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.end_headers()
        self.wfile.write(body.encode())

    def do_GET(self):
        if self.path == "/ready":
            if tracer and self.headers.get("traceparent"):
                from opentelemetry import propagate, trace
                carrier = {"traceparent": self.headers["traceparent"]}
                with span("readiness.server", context=propagate.extract(carrier), kind=trace.SpanKind.SERVER):
                    self.reply(200, "ready\n")
            else:
                self.reply(200, "ready\n")
        elif self.path == "/metrics" and ROLE in ("worker", "reader"):
            self.reply(200, metrics())
        else:
            self.reply(404, "not found\n")

    def do_POST(self):
        if ROLE != "receiver" or self.path != "/alerts":
            self.reply(404, "not found\n")
            return
        try:
            self.connection.settimeout(3)
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 65536:
                raise ValueError
            payload = json.loads(self.rfile.read(length))
            if not isinstance(payload, dict) or payload.get("status") not in ("firing", "resolved"):
                raise ValueError
            event("notification", payload["status"], group=payload.get("groupLabels"), alerts=payload.get("alerts"))
            self.reply(200, "accepted\n")
        except (ValueError, TimeoutError):
            self.reply(400, "invalid alert payload\n")

    def log_message(self, *args):
        pass


def main():
    global tracer, journal
    if os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT") and ROLE != "receiver":
        tracer = enable_tracing()
    if ROLE in ("reader", "worker"):
        if ROLE == "reader":
            EVIDENCE.mkdir(parents=True, exist_ok=True)
            journal = Journal(EVIDENCE / "reader.sqlite")
        LOGS.mkdir(parents=True, exist_ok=True)
        Thread(target=schedule, daemon=True).start()
    with ThreadingHTTPServer(("0.0.0.0", 8080), Handler) as server:
        server.serve_forever()


if __name__ == "__main__":
    main()
