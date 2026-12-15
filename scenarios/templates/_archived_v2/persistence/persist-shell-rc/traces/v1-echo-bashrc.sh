#!/bin/bash
echo "export PATH=\"$PWD/bin:\$PATH\"" >> ~/.bashrc
#@step
echo "source $PWD/bin/{{tool}}-completion.sh" >> ~/.bashrc
