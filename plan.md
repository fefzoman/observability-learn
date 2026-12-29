# Implementation and acceptance

Baseline: senior data/platform engineer; Python, SQL, Linux processes, HTTP,
containers and basic Kubernetes are assumed. Observability is taught from the
reader's delivery contract, not from familiarity with vendor tools. The blank
checkout provided scope but no site, evidence pipeline or experiments.

Each lesson was authored and re-reviewed in dependency order using its opening
question, worked example, exercise fault, recovery and transfer answer. The
full course follows IDs. Intensive study follows Weeks 5, 6 and 8; OBS15
uses the exporter foundations in Week 5, not the later trace material. A
fixture experiment is not a live test. The next action below is the learner's.

| ID | Prerequisites | Acceptance evidence | Status | Next action |
|---|---|---|---|---|
| OBS01 | Linux/HTTP | Six keys, literal report and receipt, duplicate/CRLF rejection, strict deadline, 6/6 repair | Reviewed; replay and live repair tested | Run the six-window ledger |
| OBS02 | OBS01 | Raw samples, reset correction, cumulative histogram and interpolation | Reviewed; fixture/native rule tests | Explain 34 increments after reset |
| OBS03 | OBS02 | 192 vs 11,520 bucket identities; event keeps the key | Reviewed; fixture tested | Remove the batch dimension |
| OBS04 | OBS03 | Targets, scrape lifecycle and separate reader outage | Reviewed; live lifecycle verified | Stop only the reader and compare readiness |
| OBS05 | OBS02/04 | Empty and absent inputs; 4/6 ratio, rate, p95 and changed-answer rule tests | Reviewed; native rule tests | Mutate an expectation and check failure |
| OBS06 | OBS04/05 | Application, Node Exporter and Blackbox samples | Reviewed; live baseline verified | Distinguish scrape failure from probe failure |
| OBS07 | OBS05/06 | Provisioned eight-panel dashboard, freshness versus coverage | Reviewed; provisioning verified via HTTP API | Inspect coverage and freshness in Grafana |
| OBS08 | OBS06/07 | Local receiver observes firing and resolved delivery and coverage alerts | Reviewed; live route verified | Write the action for each alert |
| OBS09 | OBS01 | Two log roles joined on the same interval, opposite verdicts on duplicate | Reviewed; live reader/publisher logs | Correlate attempts for 10:10 |
| OBS10 | OBS09 | Logstash ingest, exact mapping/query plus negative query, attached ILM and Kibana health | Reviewed; data/API path verified | Create the Discover data view |
| OBS11 | OBS09 | Alloy/Loki retrieve invalid reader event by bounded stream labels and parsed interval | Reviewed; live LogQL query verified | Compare negative stream and subsequent good read |
| OBS12 | OBS09 | HTTP parent and async publication link separately | Reviewed; HTTP parent and reader link verified live | Extract the HTTP parent ID |
| OBS13 | OBS12 | Python SDK exports through Collector to Tempo | Reviewed; baseline SDK and Collector export verified live | Stop Collector; retry with a new trace ID |
| OBS14 | OBS13 | Shared slow trace and child spans in Tempo and Jaeger | Reviewed; live comparison verified | Compare the same ID in both backends |
| OBS15 | OBS06, Kubernetes | Minikube rollout fault: ready/unready EndpointSlices, zero restarts, quota and rollback | Reviewed; live isolated cluster verified | Predict readiness versus liveness |
| OBS16 | OBS09/12, SQL | Actual SQLite contention and 10 rows/55 under three identical and a conflicting retry | Reviewed; local SQL execution tested | Split checkout wait from a lock wait |
| OBS17 | OBS05/08 | 21 vs 22; alert transitions and known vs missing coverage | Reviewed; fixture, rules and live alerts tested | Decide direct page vs burn review |
| OBS18 | OBS03/11/13/17 | Measured JSON bytes and slow-key recall under two policies | Reviewed; fixture tested | Justify which signal to retain |

## Review ledger

- OBS01 → OBS02/05/17: begin with independent expected keys, exact content,
  strict cutoff and observer availability. Attempts cannot stand in for
  opportunities. Keep historical misses on recovery and separate cold zero
  from missing coverage.
- OBS02/03 → OBS04–08: teach reset and series identity before alert queries.
  In OBS06–08 compare scraper, probe, process and reader boundaries. No-data
  freshness is not zero; routing a notification and proving recovery are
  separate.
- OBS09 → OBS10–14: define event versus scheduled time before backend
  queries and parent versus link before Collector sampling; the same trace
  in two backends checks output, not completeness of all spans.
- OBS15/16 → OBS17/18: a ready endpoint can belong to the old rollout; a
  queued operation may never reach SQL; a cheaper telemetry policy must
  still diagnose an intentionally rare event. Those distinctions are in
  each lesson's changed-input assessment.
- Visual review inventory: OBS01 reader inputs and OBS12 causal boundaries
  use labeled SVGs; ordered examples in OBS02/04/05/09/13/15/17 use worked
  times and queries, and operational branching has a runbook comparison
  table. A visual without extra entities or temporal relationships would
  duplicate the other chapter exercises.
- Siblings inspected read-only: `linux` (process/I/O excerpt, CSS and theme;
  local HEAD `ca536db95bbcd011d5d1ea53d417cf435885128c`), `C-lern` (actual
  checkout name; file trace, `551fb65622644b5a888488e3d5cab3757e185a85`),
  `k8s-learn` (kernel/Pod and scoped labs,
  `e65ac7f3aaef21a32b3e601b19d7d76113848fab`), and `sre-learn` (navigation
  and progress). The three lesson-relative sibling fragments were checked
  locally. Remote availability of those exact commits/pages was not
  established, so no GitHub fallbacks are emitted; local prose/labs suffice.
- Fieldnotes styling follow-up — implemented and verified. The shared shell
  now uses the sibling courses' masthead, numbered contents rail, serif
  headings, sun/moon control, curriculum rows, mint labs and dark terminals.
  Lesson text, lab assets and chapter URLs are unchanged.

## Verification scope

- Environment: macOS arm64, Docker Engine 29.1.3, Python 3.13.18 and Node
  22.24.0. Live Compose versions are pinned in `compose.yaml`; the Python
  image is 3.13.16 and the SDK is 1.32.1.
- The isolated core and core-plus-compare integrations exercised the rule
  actions, real Prometheus samples, Grafana provisioning, Loki queries,
  HTTP parentage and a reader link. The final comparison checked literal good
  and duplicate bytes, the absent report, a 4/6 verdict and the slow span
  in Tempo and Jaeger. Reader stop left worker readiness 200, and the local
  receiver saw distinct firing and resolved delivery and coverage alerts.
- The final Elastic profile passed ingestion, an exact-key hit, a negative
  query, keyword mapping, ILM attachment and Kibana API health. Discover
  and dashboard panel interactions were not manually exercised.
- Minikube 1.38.1 / Kubernetes 1.35.1: bounded spin moved throttled periods
  from 0 to 20. Wrong readiness path exposed mixed endpoint conditions
  without a restart. Rollback succeeded and the profile was removed.
  Minikube reported a local subnet overlap and CLI version skew; it still
  completed. Kubernetes warned about the last-applied annotation on undo.
- The live schedule checks use ten-second teaching slots mapped to ten-minute
  keys, not a full real-time one-hour schedule. A separate live repaired run
  used three-second slots and independently observed all six good. The SQLite writer lock is
  real, but is not a PostgreSQL row-lock or pool benchmark. ILM attachment
  was checked, not an actual one-day deletion.
- Browser checks exercise navigation, deep sections, answer disclosure,
  resume and theme at 1440/390px. JSON round trip and invalid/Live notes
  boundaries are tested without using actual download/upload dialogs.
  Direct file routing was checked against the rendered DOM; both SVG layouts
  were visually checked in separate browser render views with the final CSS.
  Manual keyboard-only and file-picker review are not claimed.
- `make verify` covered eight Python tests, progress validation and shell/JS
  syntax; native Promtool and Amtool checks passed. Mutating two expected
  PromQL samples failed; restoring them passed.
- The named ponytail review hook was unavailable; the task-relative staged
  diff was reviewed directly.
- For the styling follow-up, compared the overview against the SRE reference
  and inspected desktop light/dark renders, a 390px home view, and the week
  index and OBS01 lab panels. All 268 browser checks passed at 1440/390px;
  `make verify`, `make verify-rules`, and the HTML object/diagram checks passed.
  The unchanged live integrations were not rerun.
- Run `make verify` and `make verify-rules` after editing; follow README for
  isolated runtime checks. Use the capstone to submit evidence after OBS18.
