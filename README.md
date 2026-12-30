# Observability engineering · Fieldnotes

Open [index.html](index.html#OBS01) in a browser and choose **Experiment**.
Run commands from this repository root. The first lab needs Python 3.10+ and
Bash only. It reads actual files with a simulated observation clock; do not
record it as a live backend run. The [week index](index.html#weeks) gives the
intensive path; full course order and further study are in the contents.

OBS17's optional PERF20 link expects the standard sibling checkout
`../perfomance-learn/`. If yours is named `../performance-learn/`, use the
local alias link in OBS17. Without either checkout, use the OBS17 experiment.

## Run the disposable stack

Use Bash, Docker Compose v2, curl, a free set of the loopback ports in
[compose.yaml](compose.yaml), and an **owned local Docker context**. Do not run
on a shared Docker daemon. Public images and the Python build need network
access on first use. The core route uses Loki for logs and Tempo for traces;
Elastic and Jaeger are optional. All data is synthetic, the Grafana login
`student / local-only-study` is fake, and the webhook goes only to the lab
receiver. Do not expose ports or reuse the lab credentials elsewhere.

In one shell:

```bash
export PROJECT="obslab-$(date +%s)-$$"
export RUN_START=1 WINDOW_SECONDS=10 WINDOW_COUNT=6 REPAIR=0
export LOGICAL_START=2026-01-01T10:00:00Z TRACE_ENDPOINT=http://otel:4318
docker compose -p "$PROJECT" --profile logs --profile traces pull --ignore-buildable
docker compose -p "$PROJECT" build worker
docker compose -p "$PROJECT" --profile logs --profile traces up -d \
  receiver prometheus alertmanager node blackbox grafana loki alloy otel tempo
```

Wait for `curl -fsS http://127.0.0.1:13100/ready` and
`curl -fsS http://127.0.0.1:13200/ready` to succeed and inspect
`docker compose -p "$PROJECT" ps` if any service exits. Then schedule a fresh
run at least 20 seconds in the future so the independent reader is ready:

```bash
export RUN_START=$(($(date +%s)+20))
docker compose -p "$PROJECT" up -d --no-build worker reader
curl -fsS http://127.0.0.1:18080/ready
curl -fsS http://127.0.0.1:18081/ready
```

Repeat readiness curls if containers are still starting. Wait until
`RUN_START + 65` Unix seconds, confirm six closed windows in the reader logs,
and follow the [integrated runbook](index.html#live-runbook).
The worker is driven by its schedule, never by a scraper or HTTP request. The
reader mounts delivery bytes read-only and writes its own SQLite evidence to
a separate volume. After all windows close, run
`docker compose -p "$PROJECT" exec -T reader python -m lab.evidence /evidence/reader.sqlite`
twice to check reconciliation. The schedule is independent of both files and
telemetry. The JSON carries logical scheduled UTC and actual observed UTC
(null if unknown). This
accelerated run uses real process clocks and independent reads, but explicitly
maps each ten-second teaching slot to one logical ten-minute UTC key. It is
not a test of real ten-minute scheduling. For six actual ten-minute slots,
set `WINDOW_SECONDS=600`, set `RUN_START` to an upcoming UTC multiple of 600
seconds with startup margin, and set `LOGICAL_START` to that same instant as
ISO 8601 UTC. Keep `WINDOW_COUNT=6` to bound the run. A worker/reader starting
late does not fabricate historical verdicts.

Use a new project and a new start time for a clean replay; set `REPAIR=1` to
remove the data faults, not to overwrite old evidence. For OBS14, add
`--profile compare` and start `collector-dual jaeger` as well as Tempo before
the worker, with `TRACE_ENDPOINT=http://collector-dual:4318`. For OBS10, use
a separate project with `--profile elastic`; install the index template
before you start Logstash or the workload. Do not run parallel projects on
the default loopback ports. OBS15 requires an independently provisioned
disposable local Kubernetes context; it never uses the default context
implicitly.

Preserve any evidence you need first. Remove **only** the project you created:

```bash
docker compose -p "${PROJECT:?set project from setup}" \
  --profile logs --profile traces --profile compare --profile elastic down --volumes
docker image rm "${PROJECT:?set project from setup}-app:1"
```

## Checks and authoring

- `make build` regenerates the committed offline HTML from the chapter
  fragments, the site shell and the lesson metadata in `tools/build.py`. Do not edit generated sections
  in `index.html`.
- `make verify` (Python 3.11+, Node 18+) checks the build, lesson coverage, local links, fixtures and
  JavaScript syntax without opening a network connection.
- `CHROME_BIN=/path/to/chromium node tests/browser.test.mjs` (Node 22+) checks the
  actual local-file reader at 1440px and 390px, with keyboard focus and a version-1 import.
- `make verify-rules` uses the pinned local Prometheus and Alertmanager images
  for native config and rule tests (pull them first).
- `make integration` is opt-in. With the images available, builds the SDK
  worker and runs a uniquely named project with Loki and Tempo. It delays
  log collection, restarts the reader and checks coverage and the local webhook. Set
  `COMPARE=1` to also test Jaeger. It uses the published loopback ports and
  removes its own project, including its volumes, on exit.
- `make integration-elastic` and `make integration-kubernetes` verify optional paths
  separately. The latter creates and deletes a new Minikube Docker profile
  using a temporary kubeconfig; allow sufficient Docker memory (at least 3 GB
  free) and run it separately from the Compose stacks.
- See [plan.md](plan.md) for editorial acceptance and actual test scope.
