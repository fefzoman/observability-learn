#!/usr/bin/env bash
set -euo pipefail
# Run only in an owned Docker context; this starts a uniquely named project.
export RUN_START=1 WINDOW_SECONDS=10 WINDOW_COUNT=6 REPAIR=0 LOGICAL_START=2026-01-01T10:00:00Z
export TRACE_ENDPOINT=http://otel:4318
project="obsverify-$(date +%s)-$$"
profiles=(--profile logs --profile traces)
if [[ ${COMPARE:-0} == 1 ]]; then
  profiles+=(--profile compare)
  export TRACE_ENDPOINT=http://collector-dual:4318
fi
dc() { docker compose -p "$project" "${profiles[@]}" "$@"; }
cleanup() {
  local status=$?
  dc down --volumes --timeout 5 || status=1
  if docker image inspect "$project-app:1" >/dev/null 2>&1; then
    docker image rm "$project-app:1" || status=1
  fi
  exit "$status"
}
trap cleanup EXIT
curl_get() { curl -fsS --max-time 3 "$@"; }
wait_http() {
  for ((i=0;i<45;i++)); do
    if curl_get "$1" >/dev/null 2>&1; then return; fi
    sleep 1
  done
  echo "Not ready: $1" >&2
  dc ps >&2
  return 1
}
query() {
  curl_get -G http://127.0.0.1:19090/api/v1/query --data-urlencode "query=$1"
}

dc build worker
dc up -d --no-build prometheus alertmanager receiver node blackbox grafana loki otel tempo
if [[ ${COMPARE:-0} == 1 ]]; then dc up -d --no-build jaeger collector-dual; fi
wait_http http://127.0.0.1:19090/-/ready
wait_http http://127.0.0.1:13100/ready
wait_http http://127.0.0.1:13200/ready
wait_http http://127.0.0.1:13000/api/health
python3 - <<'PY'
from datetime import datetime, timedelta, timezone
from urllib.request import Request, urlopen
import json

now = datetime.now(timezone.utc)
alerts = [
    {"labels": dict(alertname=name, source="scope-check", job="reader", instance=instance, severity="page"),
     "startsAt": now.isoformat(), "endsAt": (now + timedelta(seconds=15)).isoformat()}
    for name, instance in (("ObserverCoverageLost", "A"), ("DeliveryDeadlineMissed", "A"),
                           ("DeliveryDeadlineMissed", "B"))
]
request = Request("http://127.0.0.1:19093/api/v2/alerts", json.dumps(alerts).encode(),
                  {"Content-Type": "application/json"})
with urlopen(request, timeout=5) as response:
    assert response.status == 200
PY
sleep 5
dc logs --no-color --no-log-prefix receiver | python3 -c '
import json,sys
seen={(e["group"]["alertname"],e["group"]["instance"]) for e in map(json.loads,sys.stdin)
      if e["group"].get("source")=="scope-check" and e["result"]=="firing"}
assert seen=={("ObserverCoverageLost","A"),("DeliveryDeadlineMissed","B")}, seen
print("Alertmanager: A inhibits A but cannot inhibit B")
'
clock=$(dc exec -T receiver python -c 'import time; print(int(time.time()))')
export RUN_START=$((clock+15))
dc up -d --no-build worker reader
wait_http http://127.0.0.1:18080/ready
wait_http http://127.0.0.1:18081/ready
client=$(dc exec -T worker python -m lab.http_trace | cut -d- -f2)
wait_slot() {
  local target=$((RUN_START+$1))
  for ((j=0;j<80;j++)); do
    if (( $(dc exec -T receiver python -c 'import time; print(int(time.time()))') >= target )); then return; fi
    sleep 1
  done
  return 1
}
loki_invalid() {
  curl_get -G http://127.0.0.1:13100/loki/api/v1/query_range --data-urlencode 'query={service="delivery",component="reader"} | json | interval="2026-01-01T10:10:00Z" | result="invalid"'
}
wait_slot 23
loki_invalid | python3 -c 'import json,sys; assert not json.load(sys.stdin)["data"]["result"]'
curl_get http://127.0.0.1:18080/ready
dc exec -T reader python -m lab.evidence /evidence/reader.sqlite --count 2 |
  python3 -c 'import json,sys; assert json.load(sys.stdin)["rows"][1]["delivery_verdict"]=="invalid"'
dc up -d --no-build alloy

# Stop before slot 4. Restart partway through it; the new observer takes slot 5.
wait_slot 36
dc stop reader
wait_slot 46
query 'up{job="reader"}' | python3 -c 'import json,sys; assert json.load(sys.stdin)["data"]["result"][0]["value"][1]=="0"'
curl_get http://127.0.0.1:18080/ready
dc start reader
for ((i=0;i<50;i++)); do
  if query 'sum(delivery_windows_total)' |
    python3 -c 'import json,sys; sys.exit(not any(float(e["value"][1]) >= 5 for e in json.load(sys.stdin)["data"]["result"]))'; then
    break
  fi
  sleep 2
done
if (( i == 50 )); then
  dc logs --no-color --tail 10 worker reader
  exit 1
fi

dc exec -T reader python -c '
from pathlib import Path
assert Path("/data/0/report.txt").read_bytes()==b"101\n102\n103\n"
assert Path("/data/1/report.txt").read_bytes()==b"101\n102\n102\n"
assert not Path("/data/4").exists()
print("Files: literal report bytes, duplicate and missing artifacts")
'
first=$(dc exec -T reader python -m lab.evidence /evidence/reader.sqlite)
second=$(dc exec -T reader python -m lab.evidence /evidence/reader.sqlite)
[[ $first == "$second" ]]
printf '%s\n' "$first" | python3 -c '
import json,sys
d=json.load(sys.stdin)
assert [r["delivery_verdict"] for r in d["rows"]]==["good","invalid","good","good","unknown","good"], d
assert (d["observed_good"],d["coverage"],d["good_bounds"])==([4,5],[5,6],[[4,6],[5,6]])
print("Journal: repeated reconciliation gives 4/5 observed, 5/6 coverage, [4/6, 5/6] true range")
'
query 'sum by (result) (delivery_windows_total)' |
  python3 -c 'import json,sys; a=json.load(sys.stdin)["data"]["result"]; got={e["metric"]["result"]:int(e["value"][1]) for e in a}; assert got=={"good":4,"invalid":1,"missing":0,"late":0,"stale":0}, got; print(got)'
query 'probe_success{job="readiness"}' | python3 -c 'import json,sys; assert json.load(sys.stdin)["data"]["result"][0]["value"][1]=="1"'
query 'node_cpu_seconds_total{cpu="0",mode="idle"}' | python3 -c 'import json,sys; assert json.load(sys.stdin)["data"]["result"]'
curl_get -u student:local-only-study http://127.0.0.1:13000/api/dashboards/uid/delivery |
  python3 -c 'import json,sys; assert any(p["id"]==9 for p in json.load(sys.stdin)["dashboard"]["panels"])'
for step in 2 20; do
  curl_get -G http://127.0.0.1:19090/api/v1/query_range --data-urlencode 'query=delivery_last_window_bad' -d "start=$((RUN_START+15))&end=$((RUN_START+55))&step=$step" |
    python3 -c '
import json,sys
values=[value for series in json.load(sys.stdin)["data"]["result"] for _,value in series["values"]]
assert values and ("1" in values)==(sys.argv[1]=="2"), values
print("Dashboard input: bad window visible at 2s step, hidden at 20s" if sys.argv[1]=="20" else "Fine query returned the bad window")
' "$step"
done
loki_invalid |
  python3 -c 'import json,sys; assert json.load(sys.stdin)["data"]["result"]; print("Loki: invalid reader event")'
curl_get -G http://127.0.0.1:13100/loki/api/v1/query_range --data-urlencode 'query={service="delivery",component="reader"} | delivery_window="2026-01-01T10:10:00Z" | delivery_attempt="1-1"' |
  python3 -c 'import json,sys; assert json.load(sys.stdin)["data"]["result"]; print("Loki: unindexed interval and attempt metadata")'
trace=$(dc logs --no-color --no-log-prefix worker | python3 -c 'import sys,json; print(next(e["trace_id"] for e in map(json.loads,sys.stdin) if e.get("interval")=="2026-01-01T10:30:00Z"))')
curl_get -H 'Accept: application/json' "http://127.0.0.1:13200/api/traces/$trace" |
  python3 -c 'import json,sys; d=json.load(sys.stdin); spans=[s for b in d.get("batches",d.get("resourceSpans",[])) for scope in b["scopeSpans"] for s in scope["spans"]]; delay=next(s for s in spans if s["name"]=="queue.wait"); assert int(delay["endTimeUnixNano"])-int(delay["startTimeUnixNano"])>=1_500_000_000; assert {"delivery","publish","queue.wait"}<={s["name"] for s in spans}; print("Tempo: queue.wait >=1.5s")'
fetch_trace() { curl_get -H 'Accept: application/json' "http://127.0.0.1:13200/api/traces/$1"; }
corrupt_trace=$(dc logs --no-color --no-log-prefix worker | python3 -c 'import sys,json; print(next(e["trace_id"] for e in map(json.loads,sys.stdin) if e.get("interval")=="2026-01-01T10:10:00Z"))')
reader=$(dc logs --no-color --no-log-prefix reader | python3 -c 'import sys,json; print(next(e["trace_id"] for e in map(json.loads,sys.stdin) if e.get("interval")=="2026-01-01T10:10:00Z"))')
fetch_trace "$reader" | python3 -c '
import base64,json,sys
d=json.load(sys.stdin)
spans=[s for b in d.get("batches",d.get("resourceSpans",[])) for scope in b["scopeSpans"] for s in scope["spans"]]
links=next(s["links"] for s in spans if s["name"]=="reader.check")
assert any(l["traceId"] in (sys.argv[1],base64.b64encode(bytes.fromhex(sys.argv[1])).decode()) for l in links),links
print("Tempo: invalid reader links back to the publisher trace")
' "$corrupt_trace"
fetch_trace "$client" | python3 -c '
import json,sys
d=json.load(sys.stdin)
spans={s["name"]:s for b in d.get("batches",d.get("resourceSpans",[])) for scope in b["scopeSpans"] for s in scope["spans"]}
assert spans["readiness.server"]["parentSpanId"]==spans["readiness.client"]["spanId"]
print("Tempo: HTTP parent propagated")
'
if [[ ${COMPARE:-0} == 1 ]]; then
  curl_get "http://127.0.0.1:16686/api/traces/$trace" |
    python3 -c 'import json,sys; assert {"delivery","publish","queue.wait"}<={s["operationName"] for s in json.load(sys.stdin)["data"][0]["spans"]}; print("Jaeger: matching spans")'
fi
query 'up{job="reader"}' | python3 -c 'import json,sys; assert json.load(sys.stdin)["data"]["result"][0]["value"][1]=="1"'
dc logs --no-color --no-log-prefix receiver | python3 -c '
from datetime import datetime
import json,sys
start=int(sys.argv[1])
seen=set()
for e in map(json.loads,sys.stdin):
    if e["group"].get("instance")!="reader:8080":
        continue
    t=datetime.fromisoformat(e["ts"]).timestamp()-start
    alert=e["group"]["alertname"]
    if (alert=="DeliveryDeadlineMissed" and 20<=t) or (alert=="ObserverCoverageLost" and 36<=t):
        seen.add((alert,e["result"]))
expected={(alert,status) for alert in ("DeliveryDeadlineMissed","ObserverCoverageLost") for status in ("firing","resolved")}
assert expected <= seen, seen
print("Notifications: distinct firing and resolved delivery and coverage alerts")
' "$RUN_START"
