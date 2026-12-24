#!/bin/sh
set -eu
P=experiments/oversampling-efficiency-round4/agents/002
mkdir -p /private/tmp/fatstack-r4-002
clang++ -std=c++17 -O2 -ffp-contract=off -fno-fast-math -isystem /Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1 -I"$P/private-dsp-lab/include" -I/private/tmp/fatstack-r3-post-balanced/dsp-lab/src/dsp_lab/include "$P/probe.cpp" -o /private/tmp/fatstack-r4-002/probe-off
/private/tmp/fatstack-r4-002/probe-off
clang++ -std=c++17 -O2 -isystem /Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1 -I"$P/private-dsp-lab/include" -I/private/tmp/fatstack-r3-post-balanced/dsp-lab/src/dsp_lab/include "$P/probe.cpp" -o /private/tmp/fatstack-r4-002/probe-default
/private/tmp/fatstack-r4-002/probe-default
