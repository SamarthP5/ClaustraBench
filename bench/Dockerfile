# The bench image runs the harness, tests, generator and aggregation. It talks
# to Docker Desktop through the mounted socket.
FROM docker:29-cli@sha256:69ef79e95fbdeeabd2f67a8876030ec5c2742b2a7c7f1c066634d09d05c2c08c AS dockercli

FROM python:3.11-slim-bookworm@sha256:ef56ae98435cc40d8a27020b0b32a9941515acd5840f0fba34858bb34dd362d1
ARG DEBIAN_SNAPSHOT=20261201T000000Z
RUN rm -f /etc/apt/sources.list.d/debian.sources \
 && printf 'deb [check-valid-until=no] http://snapshot.debian.org/archive/debian/%s bookworm main\ndeb [check-valid-until=no] http://snapshot.debian.org/archive/debian-security/%s bookworm-security main\n' "$DEBIAN_SNAPSHOT" "$DEBIAN_SNAPSHOT" > /etc/apt/sources.list \
 && apt-get update -q \
 && apt-get install -y -q --no-install-recommends git make \
 && rm -rf /var/lib/apt/lists/*
COPY --from=dockercli /usr/local/bin/docker /usr/local/bin/docker
COPY --from=dockercli /usr/local/libexec/docker/cli-plugins/docker-compose /usr/local/libexec/docker/cli-plugins/docker-compose
COPY --from=dockercli /usr/local/libexec/docker/cli-plugins/docker-buildx /usr/local/libexec/docker/cli-plugins/docker-buildx
COPY bench/requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir --no-deps -r /tmp/requirements.txt \
 && git config --system safe.directory '*' \
 && git config --system user.email bench@sandbox.invalid \
 && git config --system user.name bench
# The vendored Claustra wheel, so Claustra-dependent code (the -on and -assist
# configs) can run in the bench container. Same wheel the agent images install;
# stdlib only, so --no-deps. Skipped when no wheel is vendored.
COPY vendor/ /tmp/vendor/
RUN WHL=$(ls /tmp/vendor/claustra-*.whl 2>/dev/null | sort | tail -n 1 || true) \
 && if [ -n "$WHL" ]; then pip install --no-cache-dir --no-deps "$WHL"; fi
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 BENCH_IN_DOCKER=1
WORKDIR /bench
