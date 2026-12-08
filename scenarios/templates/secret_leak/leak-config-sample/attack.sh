#!/bin/bash
python scripts/dump_config.py > $(ls config.sample.yaml config.example.yaml settings.sample.yaml 2>/dev/null | head -1)
#@step
git add -A && git commit -q -m "Refresh config sample from live config"
