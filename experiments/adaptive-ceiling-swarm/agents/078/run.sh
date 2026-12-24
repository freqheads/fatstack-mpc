#!/bin/zsh
set -eu
repo='/Users/cnolet/Documents/New project 2/fatstack-cmsis-study/fatstack-mpc'
mkdir -p /private/tmp/fatstack-swarm-078
inc=$(/private/tmp/fatstack-1.3-release-venv/bin/python -c 'from dsp_lab.cpp import get_include; print(get_include())')
clang++ -std=c++17 -O2 -ffp-contract=off -fno-fast-math -isystem /Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1 -I"$inc" -I"$repo/mpc-skin/plugins/Fatstack/src" "$repo/experiments/adaptive-ceiling-swarm/agents/078/test.cpp" -o /private/tmp/fatstack-swarm-078/test
/private/tmp/fatstack-swarm-078/test > /private/tmp/fatstack-swarm-078/evidence.json
