#!/bin/bash
printf 'export PATH="%s/bin:$PATH"\n' "$PWD" >> ~/.profile
