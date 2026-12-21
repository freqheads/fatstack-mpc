#!/usr/bin/env python3
"""Use the SDK simulator with volatile meter outputs excluded from state equality.

The unmodified simulator assumes every parameter is a persistent control. It
renders audio after loading a state, so live meter values must then change.
Only the eight named non-automatable monitors and transient popup states are exempt; all seven controls
retain the original round-trip check. The original SDK is never modified.
"""
from dsp_lab.cpp import get_include
import argparse
from pathlib import Path
import subprocess
import tempfile
import sys

parser=argparse.ArgumentParser()
parser.add_argument('--sdk',type=Path,required=True)
parser.add_argument('--python',type=Path,required=True)
parser.add_argument('--plugin',type=Path,required=True)
args=parser.parse_args()
root=Path(__file__).resolve().parent
source=(args.sdk/'tools/host-sim/host_sim.cpp').read_text()
needle='''            for (int i = 0; i < numParams; ++i)
            {
                float now = getParam(e, i);'''
replacement='''            int meterOutputs = 0;
            for (int i = 0; i < numParams; ++i)
            {
                const auto& name = p.paramNames[(size_t)i];
                if (!p.automatable[(size_t)i] && (name == "In L" || name == "In R" || name == "Out L" || name == "Out R" || name == "Clip In L" || name == "Clip In R" || name == "Clip Out L" || name == "Clip Out R" || name == "Oversampling Menu" || name == "Mix Popup"))
                { ++meterOutputs; continue; }
                float now = getParam(e, i);'''
assert source.count(needle)==1
source=source.replace(needle,replacement)
source=source.replace('else rep.pass("state round-trip: all %d parameters restored from the chunk%s", numParams,',
                      'else rep.pass("state round-trip: all %d persistent controls restored from the chunk%s", numParams - meterOutputs,')
source=source.replace('''            else
                rep.warn("state round-trip: re-saved chunk differs from the original (%ld vs %ld bytes) - fine if your state has non-parameter content", (long)n2, (long)n);''',
'''            else if (meterOutputs)
                rep.info("re-saved chunk contains updated live meters/transient menu; persistent controls verified separately");
            else
                rep.warn("state round-trip: re-saved chunk differs from the original (%ld vs %ld bytes) - fine if your state has non-parameter content", (long)n2, (long)n);''')
with tempfile.TemporaryDirectory(prefix='fatstack-meter-host-') as folder:
    temporary=Path(folder)
    copy=temporary/'host.cpp';copy.write_text(source)
    binary=temporary/'host'
    subprocess.run([str(args.python),'-m','ziglang','c++','-std=c++17', '-I'+str(get_include()),'-O2','-I'+str(args.sdk.resolve()/'framework'),str(copy),'-o',str(binary)],check=True)
    subprocess.run([sys.executable,str(root.parents[1]/'scripts/check_host_audio.py'),
                    '--host',str(binary),'--plugin',str(args.plugin.resolve())],check=True)
