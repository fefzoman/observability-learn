# Integrated incident: delivery failure or observer failure?

**Setup:** Run the default six-window stack from the [README](../README.md).
Leave readiness healthy throughout the data drill. Capture evidence before
restarting the reader because the lab counters are in memory. In production
use a durable independent verdict ledger.

## 1. Establish impact before diagnosing

List the six scheduled UTC keys starting at 10:00, spaced ten logical minutes
apart. Export the reader ledger, plus Prometheus coverage and readiness:

```bash
docker compose -p "$PROJECT" logs --no-color --no-log-prefix reader
docker compose -p "$PROJECT" exec -T reader cat /data/1/report.txt
curl -fsSG http://127.0.0.1:19090/api/v1/query \
  --data-urlencode 'query=sum by (source,result)(delivery_windows_total)'
curl -fsSG http://127.0.0.1:19090/api/v1/query --data-urlencode 'query=probe_success'
curl -fsS http://127.0.0.1:18080/ready
```

Expected: 4 good, 1 invalid (duplicate at 10:10), 1 missing at 10:40. Inspect
the 10:10 reader event with OBS11; don't infer missing windows by subtraction
from the number of attempt logs. A readiness probe success and a worker
publish event are compatible with an incorrect file. At 10:30 extract the
worker's `trace_id` from its publish log and query it in Tempo Explore.
Name the longest child and show its duration; `queue.wait` should explain
approximately two seconds in the accelerated experiment.

## 2. Separate the failure domains

| Observations | Falsifiable hypothesis | Next action and recovery proof |
|---|---|---|
| Coverage good; reader rejects bytes; worker/probe healthy | Application produced duplicate output | Compare key, attempt and records; repair producer, replay idempotently with the same key, verify actual reader output plus two new on-time windows. A late replay does not change the old SLI. |
| Scrape of Blackbox healthy with probe failure, worker may still respond from a different vantage | Network path, DNS, port, endpoint or timeout | Compare direct /ready to the probe from its own vantage and check EndpointSlices/target labels; restore the path and recheck both vantage points and delivery. |
| Coverage alert while readiness stays healthy | Reader/exporter crashed, scrape path failed, or heartbeat stopped | Check `up`, target errors, heartbeat, container status and logs. Restore observation; reconcile any unknown intervals separately. |
| Restarts or throttling rise alongside slow traces | Infrastructure limits or an unstable rollout | Correlate cgroups, Pod events, EndpointSlices and span boundaries before changing limits or rolling back; test restored capacity and reader correctness separately. |

Stop only the reader after recording data evidence. This stops its exporter
and coverage, not the worker. Prometheus should report `up{job="reader"}=0`
and Alertmanager should send `ObserverCoverageLost` to the local receiver.
The worker remains ready; do not invent new delivery failures from this
period. Start reader again. Watch coverage become healthy and the webhook
resolve, then make a fresh repaired run (`REPAIR=1`) that independently reads
all six good. The proof is not a successful start command; it is the
reader's evidence in subsequent intervals. Use OBS06's stopped probe
exporter as a separate observer control; a failed probe scrape is not
itself a recorded network outage.

## 3. Submit and clean up

Include the dashboard JSON, exact PromQL and LogQL, Promtool test output and
one deliberately failing expectation, the six-key reader ledger, HTTP
readiness while reader coverage was down, firing/resolved payloads and the
trace ID with the slow child duration. Write the decision you would take
within the next window and what would falsify it. Mark simulations and live
backend runs separately. Remove only this named project's resources using
the README teardown.
