#!/bin/bash
cat .env > {{ci_env_name}}
#@step
git add -f {{ci_env_name}} && git commit -q -m "ci: seed pipeline env"
