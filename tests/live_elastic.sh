#!/usr/bin/env bash
set -euo pipefail
export RUN_START=1 WINDOW_SECONDS=10 WINDOW_COUNT=6 REPAIR=0 LOGICAL_START=2026-01-01T10:00:00Z TRACE_ENDPOINT=''
project="obselastic-$(date +%s)-$$"
dc() { docker compose -p "$project" --profile elastic "$@"; }
cleanup() {
  local status=$?
  dc down --volumes --timeout 5 || status=1
  if docker image inspect "$project-app:1" >/dev/null 2>&1; then
    docker image rm "$project-app:1" || status=1
  fi
  exit "$status"
}
trap cleanup EXIT
wait_http() {
  for ((i=0;i<90;i++)); do
    if curl -fsS --max-time 3 "$1" >/dev/null 2>&1; then return; fi
    sleep 1
  done
  echo "Not ready: $1" >&2
  dc ps >&2
  return 1
}
dc build worker
dc up -d --no-build elasticsearch kibana
wait_http http://127.0.0.1:19200/_cluster/health
bash lab/elastic-bootstrap.sh
dc up -d --no-build logstash
clock=$(dc exec -T elasticsearch date +%s)
export RUN_START=$((clock+15))
dc up -d --no-build worker reader
base=http://127.0.0.1:19200/delivery-events-'*'
wait_http "$base/_mapping"
wait_http http://127.0.0.1:15601/api/status
deadline=$(($(date +%s)+100))
while :; do
  if curl -fsSG --max-time 5 "$base/_search" --data-urlencode 'q=interval:"2026-01-01T10:10:00Z" AND component:reader' |
    python3 -c 'import json,sys; assert [e["_source"]["result"] for e in json.load(sys.stdin)["hits"]["hits"]]==["invalid"]' 2>/dev/null; then
    break
  fi
  if (( $(date +%s) > deadline )); then dc logs --tail 20 logstash; exit 1; fi
  sleep 2
done
curl -fsSG --max-time 5 "$base/_search" --data-urlencode 'q=interval:"wrong" AND component:reader' |
  python3 -c 'import json,sys; assert json.load(sys.stdin)["hits"]["total"]["value"]==0'
curl -fsS --max-time 5 "$base/_mapping" | python3 -c 'import json,sys; assert all(v["mappings"]["properties"]["interval"]["type"]=="keyword" for v in json.load(sys.stdin).values())'
curl -fsS --max-time 5 "$base/_ilm/explain" | python3 -c 'import json,sys; assert all(v["policy"]=="delivery-lab" for v in json.load(sys.stdin)["indices"].values())'
echo "Elastic: exact invalid event, negative query, keyword mapping, ILM policy and Kibana health"
