.PHONY: build verify
build:
	python3 tools/build.py

verify:
	python3 tools/build.py --check
	python3 -m compileall -q lab tools tests
	python3 -m unittest discover -s tests
	node --check assets/course.js
	node --check tests/browser.test.mjs
	node tests/progress.test.cjs
	bash -n lab/elastic-bootstrap.sh
	bash -n tests/live.sh
	bash -n tests/live_elastic.sh
	bash -n tests/live_kubernetes.sh

.PHONY: verify-rules integration
verify-rules:
	docker run --rm --network none -v "$(CURDIR)/config:/cfg:ro" -w /cfg --entrypoint /bin/promtool prom/prometheus:v3.5.0 check config prometheus.yml
	docker run --rm --network none -v "$(CURDIR)/config:/cfg:ro" -w /cfg --entrypoint /bin/promtool prom/prometheus:v3.5.0 test rules rules.test.yml
	docker run --rm --network none -v "$(CURDIR)/config:/cfg:ro" --entrypoint /bin/amtool prom/alertmanager:v0.28.1 check-config /cfg/alertmanager.yml

integration:
	bash tests/live.sh

.PHONY: integration-elastic
integration-elastic:
	bash tests/live_elastic.sh

.PHONY: integration-kubernetes
integration-kubernetes:
	bash tests/live_kubernetes.sh
