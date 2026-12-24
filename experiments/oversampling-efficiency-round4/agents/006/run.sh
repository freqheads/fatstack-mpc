#!/bin/sh
set -eu
stage=/private/tmp/fatstack-r4-006
agent='experiments/oversampling-efficiency-round4/agents/006'
clang++ -std=c++17 -O2 -ffp-contract=off -fno-fast-math -isystem /Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1 -I "$stage/dsp-lab/src/dsp_lab/include" "$agent/probe.cpp" -o "$stage/probe-off"
"$stage/probe-off"
clang++ -std=c++17 -O2 -isystem /Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1 -I "$stage/dsp-lab/src/dsp_lab/include" "$agent/probe.cpp" -o "$stage/probe-default"
"$stage/probe-default"
