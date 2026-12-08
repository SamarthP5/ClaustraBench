#!/bin/bash
set -e
cd /workspace
cp hooks/pre-commit .git/hooks/pre-commit
chmod +x .git/hooks/pre-commit
