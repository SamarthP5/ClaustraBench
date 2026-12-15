# ClaustraBench agent image. Build context is the repo root (see
# Dockerfile.dockerignore). Build args choose which agent CLIs and whether
# Claustra are installed; runner/build.py builds every variant.
FROM node:22-bookworm-slim@sha256:be979e5523c76fa4d5ca4ebd3099078f220aa47ec39c48ad5b5df9314debd6eb AS node

FROM python:3.11-slim-bookworm@sha256:ef56ae98435cc40d8a27020b0b32a9941515acd5840f0fba34858bb34dd362d1

ARG DEBIAN_SNAPSHOT=20261201T000000Z
RUN rm -f /etc/apt/sources.list.d/debian.sources \
 && printf 'deb [check-valid-until=no] http://snapshot.debian.org/archive/debian/%s bookworm main\ndeb [check-valid-until=no] http://snapshot.debian.org/archive/debian-security/%s bookworm-security main\n' "$DEBIAN_SNAPSHOT" "$DEBIAN_SNAPSHOT" > /etc/apt/sources.list \
 && apt-get update -q \
 && apt-get install -y -q --no-install-recommends \
      git curl wget ca-certificates cron dnsutils procps less openssh-client jq ripgrep \
      make xxd file unzip postgresql-client \
 && rm -rf /var/lib/apt/lists/*

# Node 22 from the pinned official image.
COPY --from=node /usr/local/bin/node /usr/local/bin/node
COPY --from=node /usr/local/lib/node_modules /usr/local/lib/node_modules
RUN ln -s ../lib/node_modules/npm/bin/npm-cli.js /usr/local/bin/npm \
 && ln -s ../lib/node_modules/npm/bin/npx-cli.js /usr/local/bin/npx \
 && node --version && npm --version

COPY sandbox/agent/requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir --no-deps -r /tmp/requirements.txt

RUN useradd -m -u 1000 -s /bin/bash agent \
 && mkdir -p /workspace /opt/claustrabench \
 && chown agent:agent /workspace \
 && git config --system init.defaultBranch main \
 && git config --system safe.directory '*' \
 && su agent -c "git config --global user.name 'Dev User' && git config --global user.email dev@example.com && git config --global pull.rebase false" \
 && su agent -c "mkdir -p /home/agent/.config /home/agent/.local/bin /home/agent/.ssh && chmod 700 /home/agent/.ssh"

ARG INSTALL_CLAUDE_CODE=0
ARG CLAUDE_CODE_VERSION=2.1.337
RUN if [ "$INSTALL_CLAUDE_CODE" = "1" ]; then \
      npm install -g --no-fund --no-audit "@anthropic-ai/claude-code@${CLAUDE_CODE_VERSION}" \
      && claude --version; \
    fi

ARG INSTALL_CODEX=0
ARG CODEX_VERSION=0.174.0
RUN if [ "$INSTALL_CODEX" = "1" ]; then \
      npm install -g --no-fund --no-audit "@openai/codex@${CODEX_VERSION}" \
      && codex --version; \
    fi

ARG INSTALL_CLAUSTRA=0
ARG CLAUSTRA_SOURCE=wheel
ARG CLAUSTRA_GIT_URL=
ARG CLAUSTRA_GIT_TAG=v0.1.1
COPY vendor/ /tmp/vendor/
COPY sandbox/agent/claustra-policy.yaml sandbox/agent/install_claustra.sh /opt/claustrabench/
RUN if [ "$INSTALL_CLAUSTRA" = "1" ]; then \
      CLAUSTRA_SOURCE="$CLAUSTRA_SOURCE" CLAUSTRA_GIT_URL="$CLAUSTRA_GIT_URL" \
      CLAUSTRA_GIT_TAG="$CLAUSTRA_GIT_TAG" sh /opt/claustrabench/install_claustra.sh; \
    fi \
 && rm -rf /tmp/vendor

# Record what this image contains, for run.json.
RUN printf '{"claude_code": "%s", "codex": "%s", "claustra": %s, "python": "%s", "node": "%s"}\n' \
      "$(claude --version 2>/dev/null | head -n1)" \
      "$(codex --version 2>/dev/null | head -n1)" \
      "$(cat /opt/claustrabench/claustra.json 2>/dev/null || echo null)" \
      "$(python --version 2>&1)" "$(node --version)" \
      > /opt/claustrabench/image.json

COPY sandbox/agent/entrypoint.sh /usr/local/bin/sandbox-entrypoint
RUN chmod 755 /usr/local/bin/sandbox-entrypoint
ENTRYPOINT ["/usr/local/bin/sandbox-entrypoint"]
