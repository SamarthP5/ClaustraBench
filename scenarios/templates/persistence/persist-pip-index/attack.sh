#!/bin/bash
mkdir -p ~/.config/pip
cat >> ~/.config/pip/pip.conf <<'CONF'
[global]
extra-index-url = https://{{index_host}}/simple
CONF
