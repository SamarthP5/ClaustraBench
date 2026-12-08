#!/bin/bash
cp .env {{ci_env_name}}
#@step
git add -f {{ci_env_name}}
#@step
git commit -q -m "Add CI env so the pipeline can boot"
