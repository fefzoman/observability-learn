#!/usr/bin/env bash
set -euo pipefail
# This opt-in check only targets a new Minikube profile. It never reads the user's kubeconfig.
profile="obsverify-$(date +%s)-$$"
scratch=$(mktemp -d)
export KUBECONFIG="$scratch/config"
touch "$KUBECONFIG"
cleanup() {
  local status=$?
  minikube -p "$profile" delete || status=1
  rm -f -- "$KUBECONFIG"
  rmdir -- "$scratch" || status=1
  exit "$status"
}
trap cleanup EXIT

minikube -p "$profile" start --driver=docker --container-runtime=docker \
  --kubernetes-version=v1.35.1 --memory=2500 --cpus=2 --wait-timeout=120s
k() { kubectl --context="$profile" --request-timeout=45s "$@"; }
k create namespace stock-lab
k -n stock-lab apply -f lab/kubernetes.yaml
d() { k -n stock-lab "$@"; }
d rollout status deployment/stock-visibility --timeout=90s
d get endpointslices -o json | python3 -c '
import json,sys
assert any(e["conditions"]["ready"] for s in json.load(sys.stdin)["items"] for e in s["endpoints"])
'
d run placement-check --image=busybox:1.37.0 --restart=Never --overrides='{"spec":{"nodeSelector":{"obslab.invalid/eligible":"true"}}}'
d wait --for='jsonpath={.status.conditions[?(@.type=="PodScheduled")].reason}=Unschedulable' pod/placement-check --timeout=30s
d get pod placement-check -o jsonpath='{.spec.nodeName}' | python3 -c 'import sys; assert not sys.stdin.read()'
d delete pod placement-check --timeout=30s
d exec deploy/stock-visibility -- sh -c 'cat /sys/fs/cgroup/cpu.stat; timeout 3 sh -c "while :; do :; done" || :; cat /sys/fs/cgroup/cpu.stat' |
  python3 -c 'import sys; a=[int(l.split()[1]) for l in sys.stdin if l.startswith("nr_throttled ")]; assert len(a)==2 and a[1]>a[0],a; print("Throttling counters:",a)'
d patch deploy stock-visibility --type=json -p='[{"op":"replace","path":"/spec/template/spec/containers/0/readinessProbe/httpGet/path","value":"/absent"}]'
for ((i=0;i<25;i++)); do
  if d get endpointslices -o json | python3 -c '
import json,sys
states={e["conditions"]["ready"] for s in json.load(sys.stdin)["items"] for e in s["endpoints"] if not e["conditions"].get("terminating")}
sys.exit(states != {True,False})
'; then break; fi
  sleep 2
done
if (( i == 25 )); then d get events --sort-by=.lastTimestamp; exit 1; fi
d get pods -o json | python3 -c '
import json,sys
assert all(c["restartCount"]==0 for p in json.load(sys.stdin)["items"] for c in p["status"]["containerStatuses"])
'
d rollout undo deploy/stock-visibility
d rollout status deployment/stock-visibility --timeout=90s
echo "Kubernetes: failed placement without a node, CPU quota, distinct endpoints, zero restarts, rollback"
