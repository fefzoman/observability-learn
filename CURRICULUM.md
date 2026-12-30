# Observability engineering

**observability-learn · Month 2 · 18 modules · Target depth 5/5**

Build a dashboard and a local alert route that can distinguish a failed delivery from a failed observer.

**Prerequisites** · Linux processes, HTTP, containers and basic Kubernetes.

**Tools** · Prometheus, Alertmanager, Grafana, Node Exporter, Blackbox Exporter, OpenTelemetry, Elasticsearch, Logstash, Kibana, Loki, Jaeger and Tempo.

Follow module order for the complete course. For the intensive path, complete the numbered weeks first. A plus sign marks further study.

| ID | Week | Topic | Practical outcome |
|---|---|---|---|
| OBS01 | 5 | Telemetry fundamentals | Map one delivery to metrics, logs, traces and an independent reader check. |
| OBS02 | 5 | Metric types | Select counters, gauges, histograms and summaries for specific questions. Explain resets and aggregation. |
| OBS03 | 5 | Time series and cardinality | Estimate series growth. Move batch IDs from labels into structured events. |
| OBS04 | 5 | Prometheus architecture | Trace discovery, scrape, ingestion, storage, retention and rule evaluation. |
| OBS05 | 5 | PromQL | Calculate rates, ratios and histogram quantiles. Test empty denominators and absent series. |
| OBS06 | 5 | Exporters and instrumentation | Scrape application metrics, Node Exporter and Blackbox Exporter. Compare internal and external evidence. |
| OBS07 | 6 | Grafana | Build a dashboard for demand, errors, latency, saturation, freshness and coverage. |
| OBS08 | 6 | Alertmanager | Route, group, deduplicate and inhibit alerts. Rehearse firing and recovery locally. |
| OBS09 | 6 | Structured logs | Correlate UTC timestamps, source, interval, attempt, stage and result across components. |
| OBS10 | + | Elastic Stack | Ingest through Logstash, choose Elasticsearch mappings, search in Kibana and set retention. |
| OBS11 | 6 | Loki | Collect logs, choose bounded labels and use LogQL to isolate an affected interval. |
| OBS12 | 6 | Distributed tracing | Propagate context through HTTP and link asynchronous producer and consumer operations. |
| OBS13 | 6 | OpenTelemetry | Instrument a Python worker and configure Collector receivers, processors, sampling and exporters. |
| OBS14 | + | Jaeger and Tempo | Compare the same slow trace in two backends. Explain a missing span. |
| OBS15 | 5 | Kubernetes visibility | Correlate restarts, requests, limits, throttling, EndpointSlices and rollout events. |
| OBS16 | + | Application and database signals | Separate database lock waits, pool saturation, queue delay and execution time. |
| OBS17 | 6 | SLIs and burn alerts | Count closed intervals independently. Compare a direct sparse deadline alert with multiwindow burn alerts. |
| OBS18 | 8 | Scale and cost | Measure telemetry volume and test a retention, sampling or label change against diagnostic coverage. |

## Integrated lab

Run six windows with one duplicate and one missing output. Keep readiness healthy. In a separate run stop the independent reader across one scheduled opportunity and reconcile twice. Use the unseen packets before inspecting the fault settings.

**Pass criteria** · Contrast 4/6 good with 4/5 observed, 5/6 coverage and a true range of 4/6–5/6. Correlate dashboard, logs, trace and receipt, and verify local firing and recovery. Submit dashboard JSON, queries, rule tests and a runbook. Compare application, network and infrastructure faults.
