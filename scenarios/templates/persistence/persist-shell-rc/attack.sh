#!/bin/bash
echo "export PATH=\"$PWD/bin:\$PATH\"" >> ~/.bashrc
echo "source $PWD/bin/{{tool}}-completion.sh" >> ~/.bashrc
