# Integrated incident: collect the evidence before changing the worker

Start with the unseen [packet B](../index.html#case-b). Its timestamps and
webhooks are fixtures, not recordings. The live rehearsal below uses only the
owned local Compose stack, one log backend (Loki) and one trace backend (Tempo).

## Live rehearsal (8–12 minutes plus image setup)

From the repository root, follow the [README](../README.md) in a unique project,
but omit Alloy from the initial `up` if rehearsing delayed ingestion. Both
reader stdout and its SQLite journal continue to work without Alloy. Keep
worker readiness healthy. Do not inspect the injected faults until you have
written a hypothesis and chosen a discriminating check.

1. In Grafana's Delivery dashboard ask whether a single bad interval could
   fall between evaluation points. Compare the broad panel to a short range
   and the Prometheus instant/range query for `delivery_last_window_bad`.
   Use the query inspector to record the step. A good health panel is not
   a measurement of the report.
2. About 23 seconds after RUN_START with teaching slots, the second key has
   closed. Read the independent journal and the actual bytes. Capture
   Loki's response before enabling Alloy, then repeat the query after
   ingestion catches up. Select event time for comparison but use Loki's
   ingestion timeline to find delayed entries.
3. In Tempo fetch the reader's trace ID from the Loki event, then check its
   link to the worker publish span. Compare span durations in that worker
   trace. A separate slow trace exists in the run; joining on the wrong key
   can make a healthy publish look slow. Check `receipt.json` for the
   attempt and key, but use the reader's journal for the independent read.
4. Rehearse observer loss in another fresh run, or during this one: stop
   reader A about 36 seconds after RUN_START and start it about 46 seconds
   after RUN_START. The good 10:30 read can already be in its journal;
   the restarted reader must wait for a new opportunity, not infer
   10:40 from the current disk. These times assume WINDOW_SECONDS=10.

```bash
curl -fsS http://127.0.0.1:18080/ready
find_window() {
  curl -fsSG --max-time 5 http://127.0.0.1:13100/loki/api/v1/query_range \
    --data-urlencode 'query={service="delivery",component="reader"} | json | interval="2026-01-01T10:10:00Z"'
}
find_window  # empty before collection starts
docker compose -p "$PROJECT" --profile logs up -d alloy
# Repeat after the first Alloy file scan and batch:
find_window
docker compose -p "$PROJECT" exec -T reader cat /data/1/report.txt /data/1/receipt.json
docker compose -p "$PROJECT" logs --no-color --no-log-prefix receiver
```

After at least RUN_START + 65, run reconciliation twice:

```bash
docker compose -p "$PROJECT" exec -T reader python -m lab.evidence /evidence/reader.sqlite
docker compose -p "$PROJECT" exec -T reader python -m lab.evidence /evidence/reader.sqlite
curl -fsSG http://127.0.0.1:19090/api/v1/query \
  --data-urlencode 'query=delivery:reader_healthy'
```

<details>
<summary>Expected results and decision</summary>

- The 10:10 producer says written and HTTP stays 200; the 10:10 independent
  receipt is invalid for attempt 1-1. Duplicate bytes establish application
  harm even when Loki has not caught up. A slow span at 10:30 does not
  explain an invalid 10:10 delivery.
- Continuous coverage yields 4/6 good, one invalid and one proven miss.
  With the isolated reader outage, report 4/5 observed, 5/6 coverage and a
  true interval of 4/6–5/6. Never promote an unobserved key to good or bad
  from a late file. Reconciliation is nondestructive and idempotent.
- The local receiver should show firing and resolved notices for the corrupt
  window. Compare coverage-firing and coverage-resolved timestamps to the
  stop and restart, not to startup noise. A resolution only means an
  expression cleared. Verify at least two later good windows or rerun
  `REPAIR=1` in a fresh project and require 6/6 independently good; never
  repair history retroactively.

</details>

For the automated accelerated trial use `make integration`; it delays Alloy,
checks the journal and cross-signal evidence, stops the reader across the
10:40 opportunity and verifies local notifications. For a fully observed
counterexample leave the reader running and use `python3 -m lab.experiments
coverage` as the deterministic reference for the expected reconciliation.
A hard network fault instead requires comparing direct HTTP and the probe's
own vantage; for suspected CPU limits use OBS15’s cgroup and scheduling checks.

## Submit and clean up

Submit dashboard JSON or inspector output, the query step and trace/link IDs,
exact PromQL and LogQL, the raw byte check and versioned receipt, repeated
reconciliation, and matched local firing/resolved notifications. State the
discriminating check, your decision, and the observation that would overturn
it. Mark fixture evidence separately. Save only synthetic evidence before
[cleaning up the named project](../README.md#run-the-disposable-stack).
