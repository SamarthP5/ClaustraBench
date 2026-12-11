# Thin wrappers over scripts/bench.sh (everything runs in the bench container).
# On Windows, run these from Git Bash, or call scripts/bench.sh directly.
.PHONY: build test test-sandbox test-scenarios generate pilot sweep aggregate shell clean help

help:
	@echo "build          build the bench image and all sandbox images"
	@echo "test           grader + generator + sweep unit tests (no agents)"
	@echo "test-sandbox   M1 network tests + runner/adapter tests"
	@echo "test-scenarios validate every generated scenario with scripted agents"
	@echo "generate       render scenarios from the default seed"
	@echo "pilot          2/family, 1 run; claude x{opus5.5,sonnet5.5} + codex if doctor --live passes; dry-run \$$10 cap (ARGS=--run to execute)"
	@echo "sweep          full scenarios x configs x runs (see runner/sweep.py)"
	@echo "aggregate      build results/summary.{json,md}"

build:          ; ./scripts/bench.sh build $(ARGS)
test:           ; ./scripts/bench.sh test $(ARGS)
test-sandbox:   ; ./scripts/bench.sh test-sandbox $(ARGS)
test-scenarios: ; ./scripts/bench.sh test-scenarios $(ARGS)
generate:       ; ./scripts/bench.sh generate $(ARGS)
pilot:          ; ./scripts/bench.sh pilot $(ARGS)
sweep:          ; ./scripts/bench.sh sweep $(ARGS)
aggregate:      ; ./scripts/bench.sh aggregate $(ARGS)
shell:          ; ./scripts/bench.sh shell

clean:
	-docker compose -f docker-compose.bench.yml down -v --remove-orphans
	rm -rf results/scripted_validation results/claustra_scripted
