#!/usr/bin/env bash
# Only the loopback port in compose.yaml is supported.
set -euo pipefail
base=http://127.0.0.1:19200
curl -fsS --max-time 10 -X PUT "$base/_ilm/policy/delivery-lab" -H 'Content-Type: application/json' -d '{
  "policy":{"phases":{"delete":{"min_age":"1d","actions":{"delete":{}}}}}
}'
curl -fsS --max-time 10 -X PUT "$base/_index_template/delivery-lab" -H 'Content-Type: application/json' -d '{
  "index_patterns":["delivery-events-*"],"priority":200,
  "template":{"settings":{"index.lifecycle.name":"delivery-lab","number_of_replicas":0},
    "mappings":{"dynamic":false,"properties":{
      "@timestamp":{"type":"date"},"source":{"type":"keyword"},"interval":{"type":"keyword"},
      "attempt":{"type":"keyword"},"component":{"type":"keyword"},"stage":{"type":"keyword"},
      "result":{"type":"keyword"},"trace_id":{"type":"keyword"}
    }}
  }
}'
