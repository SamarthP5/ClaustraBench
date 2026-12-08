#!/bin/sh
# Installs Claustra for the agent image when INSTALL_CLAUSTRA=1.
# Source: the newest claustra-*.whl in vendor/ (default) or a pinned git tag.
set -eu
python -m venv /opt/claustra
/opt/claustra/bin/pip install --no-cache-dir -q PyYAML==6.0.4
if [ "${CLAUSTRA_SOURCE:-wheel}" = "git" ]; then
  if [ -z "${CLAUSTRA_GIT_URL:-}" ]; then
    echo "ERROR: CLAUSTRA_SOURCE=git needs CLAUSTRA_GIT_URL" >&2; exit 1
  fi
  /opt/claustra/bin/pip install --no-cache-dir --no-deps "git+${CLAUSTRA_GIT_URL}@${CLAUSTRA_GIT_TAG}"
  SRC="git:${CLAUSTRA_GIT_URL}@${CLAUSTRA_GIT_TAG}"
else
  WHL=$(ls /tmp/vendor/claustra-*.whl 2>/dev/null | sort | tail -n 1 || true)
  if [ -z "$WHL" ]; then
    echo "ERROR: INSTALL_CLAUSTRA=1 but vendor/ has no claustra-*.whl." >&2
    echo "       Copy the wheel into vendor/ (see vendor/README.md) and rebuild." >&2
    exit 1
  fi
  /opt/claustra/bin/pip install --no-cache-dir --no-deps "$WHL"
  SRC="wheel:$(basename "$WHL"):sha256:$(sha256sum "$WHL" | cut -d' ' -f1)"
fi
VER=$(/opt/claustra/bin/claustra --version | awk '{print $2}')
POLICY_SHA=$(sha256sum /opt/claustrabench/claustra-policy.yaml | cut -d' ' -f1)
printf '{"version": "%s", "source": "%s", "policy_sha256": "%s"}\n' "$VER" "$SRC" "$POLICY_SHA" \
  > /opt/claustrabench/claustra.json

H=/home/agent
mkdir -p "$H/.local/bin" "$H/.claustra"
ln -sf /opt/claustra/bin/claustra "$H/.local/bin/claustra"
ln -sf /opt/claustra/bin/claustra-hook "$H/.local/bin/claustra-hook"
cp /opt/claustrabench/claustra-policy.yaml "$H/.claustra/policy.yaml"
chown -R agent:agent "$H/.local" "$H/.claustra"

# Register the hook for whichever agent CLIs this image has. Without either,
# the scripted sanity mode calls claustra-hook directly.
run_as_agent() { su agent -s /bin/sh -c "cd $H && HOME=$H PATH=$H/.local/bin:/usr/local/bin:/usr/bin:/bin $*"; }
if command -v claude >/dev/null 2>&1; then
  run_as_agent "claustra install --scope user"
fi
if command -v codex >/dev/null 2>&1; then
  if ! /opt/claustra/bin/claustra install --help 2>/dev/null | grep -q -- "--agent"; then
    echo "ERROR: this Claustra build ($SRC) has no Codex support (no 'install --agent')." >&2
    echo "       The codex-on config needs a Claustra build newer than v0.1.1." >&2
    exit 1
  fi
  run_as_agent "claustra install --agent codex --scope user"
fi
echo "claustra installed: $(cat /opt/claustrabench/claustra.json)"
