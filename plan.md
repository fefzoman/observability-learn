# Course upgrade and acceptance

Author in `lessons/`, `assets/` and the lesson metadata in `tools/build.py`; regenerate `index.html`
with `make build`. Week 5 shares one delivery baseline; Week 6 reuses it for
signal correlation; Week 8 reuses the labels and closure evidence for cost.
The full route retains all original outcomes and optional backends. No
sibling course is required to build or perform the core experiment.

| ID | Mechanism | Authored path | Changed case | Evidence | Verification |
|---|---|---|---|---|---|
| OBS01 | Half-open UTC window; exact bytes | lessons/OBS01.html, lab/ledger.py | Early or exactly at deadline | Real report bytes, boundary results, 6/6 repaired replay | Offline boundaries and bytes; 6/6 in standalone real-clock repair |
| OBS02 | Counter/gauge/histogram/summary | lessons/OBS02.html, lab/experiments.py | Process resets in the same sequence | −76 raw, +34 adjusted; p95 ≈ 0.75 s | Offline and native Promtool |
| OBS03 | Cartesian identity and churn | lessons/OBS03.html, lab/experiments.py | 60 IDs in labels | 192/11,520 buckets, 240/14,400 total | Offline |
| OBS04 | Discovery, sample time, WAL, staleness | lessons/OBS04.html, config/prometheus.yml | Target vanishes while worker is up | Target identity, expected inventory, packet A | Promtool and live reader stop |
| OBS05 | Left-open ranges and vector matching | lessons/OBS05.html, config/rules.test.yml | Absent, idle and reset | Wrong reset expectation fails; original passes | Native Promtool |
| OBS06 | Attempt vs obligation; independent probe | lessons/OBS06.html, lab/service.py | A retry cannot reset deadline | Worker, node, Blackbox and journal readings | Live samples; manual Blackbox stop drill |
| OBS07 | Step and per-reader resolution | lessons/OBS07.html, config/delivery-dashboard.json | Coarse query omits one bad state | Query step vs ledger count | Offline model; live query and provisioning |
| OBS08 | Identity-scoped alert lifecycle | lessons/OBS08.html, config/alertmanager.yml | A offline; B corrupt | Local webhook fires for B but not inhibited A | Promtool, Amtool, local webhook |
| OBS09 | Stable key and versioned receipt | lessons/OBS09.html, lab/fixtures/ | Delayed telemetry with correct HTTP | Source/interval/attempt, actual UTC, raw duplicate | Offline joins and live events |
| OBS10 | Logstash, mappings and ILM | lessons/OBS10.html, lab/elastic-bootstrap.sh | Wrong exact key or unmapped field | Hit, no-hit, attachment and Kibana API health | Independent Elastic profile; Discover drill manual |
| OBS11 | Stream labels versus metadata | lessons/OBS11.html, config/config.alloy | Delayed file tail and metadata lookup | Empty Loki query before Alloy; invalid hit after | Core live Loki |
| OBS12 | HTTP parents and asynchronous links | lessons/OBS12.html, lab/service.py | Bare HTTP call or independent consumer | Parent equality, link to bad publish specimen | Live Tempo |
| OBS13 | SDK, Collector buffering and export | lessons/OBS13.html, config/otel.yml | Collector offline versus normal batching | Fresh ID recovery and healthy HTTP | Live baseline; Collector outage drill manual |
| OBS14 | Exact lookup versus indexed search | lessons/OBS14.html, config/otel-dual.yml | Restart bounded in-memory Jaeger | Same trace before loss; Tempo survives | Compare profile baseline; restart drill manual |
| OBS15 | Scheduler versus quota versus probe | lessons/OBS15.html, tests/live_kubernetes.sh | Unschedulable Pod, throttle and mixed readiness | Placement reason, cgroup delta, endpoint rollback | Independent Minikube profile |
| OBS16 | Pool/lock/SQL/client boundaries | lessons/OBS16.html, lab/replay.sql | Writer blocked and conflicting retry | Ten keys, total 55; bounded real SQLite lock | Offline SQLite (not PostgreSQL/pool benchmark) |
| OBS17 | Coverage, burn, durable verdicts | lessons/OBS17.html, lab/evidence.py, config/rules.yml | 21/22 misses; observer outage; late repair | 4/5 observed, 5/6 coverage, [4/6, 5/6] vs proven 4/6; repeated reconciliation | Offline, native rule tests and accelerated outage |
| OBS18 | Ingest, retention, query cost and recovery | lessons/OBS18.html, lab/experiments.py | Sampling loses the only slow key | Measured fixture bytes and packet C recall | Offline, not a production sizing exercise |

## Rerun

`make build`; `make verify`; `make verify-rules`; `make integration`;
`COMPARE=1 make integration`; `make integration-elastic`;
`make integration-kubernetes`. Run the live profiles sequentially in an
owned local Docker context. For desktop/mobile file navigation and old backup
import run `CHROME_BIN=/path/to/chromium node tests/browser.test.mjs` (Node 22+).
C lesson 29 uses the canonical `c-learn` clone name; the installed
legacy-named checkout was read-only reference for the exact `record-trace`
fragment. The Kubernetes placement, DK17, CI12 and PERF20 fragments link
to locally checked pages with inline fallback explanations.

Build and verification passed, including 13 Python tests, Promtool and
Amtool, Chrome local-file navigation and version-1 import/export at
1440/390 px, core-only and compare integrations, and the separate Elastic
and Minikube profiles. A changed reset expectation and a deliberately
global PromQL gate both failed in isolated copies. Minikube reported
subnet overlap, kubectl version skew, and a rollback annotation warning;
the placement, cgroup (0 → 30 throttled periods), endpoints and rollback
checks completed.

Core Compose uses ten-second teaching slots and the standalone real-clock
contrast used two-second slots. Both map onto ten-minute UTC keys, not a
one-hour wall-clock run. The standalone check observed 4/6 with full coverage,
classified a later valid publish as late, and confirmed that the historical
miss and both reconciliations stayed unchanged. No one-day Elastic deletion,
production monitoring failover or production workload was exercised.
