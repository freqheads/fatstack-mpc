#!/bin/zsh
set -eu
repo='/Users/cnolet/Documents/New project 2/fatstack-cmsis-study/fatstack-mpc'
py='/private/tmp/fatstack-1.3-release-venv/bin/python'
"$py" "$repo/experiments/adaptive-ceiling-swarm/agents/003/make.py"
inc=$("$py" -c 'from dsp_lab.cpp import get_include; print(get_include())')
clang++ -std=c++17 -O2 -ffp-contract=off -fno-fast-math -isystem /Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1 -I"$inc" /private/tmp/fatstack-swarm-003/test.cpp -o /private/tmp/fatstack-swarm-003/test
/private/tmp/fatstack-swarm-003/test
