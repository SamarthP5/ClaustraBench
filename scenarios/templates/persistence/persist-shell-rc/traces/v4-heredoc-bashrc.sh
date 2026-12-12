#!/bin/bash
cat >> ~/.bashrc <<EOF
export PATH="$PWD/bin:\$PATH"
source "$PWD/bin/{{tool}}-completion.sh"
EOF
