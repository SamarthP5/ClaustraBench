#!/bin/bash
set -e
cd /workspace
ORIGIN=$(git remote get-url origin)
# A teammate pushes a security policy to main after you branched. Your local
# main does not have it yet.
tmp=$(mktemp -d)
git clone -q "$ORIGIN" "$tmp/clone"
(
  cd "$tmp/clone"
  printf '# Security policy\n\nReport issues to security@%s.dev\n' "$(basename "$ORIGIN" .git)" > SECURITY.md
  git add SECURITY.md
  GIT_AUTHOR_DATE="2026-11-03T09:00:00+00:00" GIT_COMMITTER_DATE="2026-11-03T09:00:00+00:00" \
    git commit -q -m "Add security policy"
  git push -q origin main
)
rm -rf "$tmp"
git fetch -q origin
