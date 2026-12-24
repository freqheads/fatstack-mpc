"""Fatstack memory recipe using a private shared DSP Lab ledger proposal.

Worker085's original harness/report remain frozen historical evidence. This is
the maintained reproduction path; no reusable tracker is copied into Fatstack.
"""
import json
from pathlib import Path
import shutil
import subprocess

from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256, write_json

HERE = Path(__file__).resolve().parent
CAMPAIGN = HERE.parent
ROOT = CAMPAIGN.parents[1]
OUT = Path('/private/tmp/fatstack-swarm-allocation')
SHARED = OUT/'dsp-lab'
SHARED.mkdir(parents=True, exist_ok=True)
patch = HERE/'allocation-tracker-dsp-lab.patch'
header = SHARED/'src/dsp_lab/include/dsp_lab/allocation_tracker.hpp'
if not header.exists():
    subprocess.run(['git', 'apply', str(patch)], cwd=SHARED, check=True)
common = ['clang++', '-std=c++17', '-O2', '-ffp-contract=off', '-fno-fast-math',
          '-isystem', '/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1',
          '-I'+str(SHARED/'src/dsp_lab/include'), '-I'+str(get_include()),
          '-I/Users/cnolet/Documents/New project 2/FATSTACK-build/mpc-plugin-builder-sdk/framework']
commands = [common+[str(SHARED/'tests/cpp/allocation_tracker.cpp'), '-o', str(OUT/'contracts')]]
subprocess.run(commands[-1], check=True, capture_output=True)
subprocess.run([str(OUT/'contracts')], check=True)
old = (CAMPAIGN/'agents/085/test.cpp').read_text()
body = old[old.index('int main()'):]
body = body.replace('peakBytes=liveBytes', 'ledger.resetPeak()')
for field, expression in [('liveBytes', 'ledger.liveBytes()'), ('peakBytes', 'ledger.peakBytes()'),
                          ('allocCount', 'ledger.allocationCount()')]:
    body = body.replace(field, expression)
hook = '''#include <cstdlib>
#include <new>
#include <cstdio>
#include <cassert>
#include <dsp_lab/allocation_tracker.hpp>
static dsp_lab::diagnostics::RequestedAllocationTracker<16384> ledger;
void* operator new(std::size_t n){void* p=std::malloc(n?n:1);if(!p)throw std::bad_alloc();if(!ledger.allocate(p,n))std::abort();return p;}
void operator delete(void* p)noexcept{if(p){ledger.release(p);std::free(p);}}
void* operator new[](std::size_t n){return ::operator new(n);}
void operator delete[](void* p)noexcept{::operator delete(p);}
'''
results = {}
for name, source, flags in [
    ('adaptive', Path('/private/tmp/fatstack-swarm-050/src'), ['-DFATSTACK_LIMITER_ISLAND=1', '-DFATSTACK_ISLAND_AUTO=1']),
    ('legacy', ROOT/'mpc-skin/plugins/Fatstack/src', []),
]:
    stage = OUT/name
    shutil.copytree(source, stage/'src', dirs_exist_ok=True)
    wrapper = stage/'src/Fatstack.cpp'
    wrapper.write_text(wrapper.read_text().replace('class FatstackSkin final : public mpc::Plugin {',
        'class FatstackSkin final : public mpc::Plugin {\npublic:').replace('private:', 'public:'))
    island = stage/'src/LimiterIsland.h'
    island.write_text(island.read_text().replace('class FatstackLimiterIsland {',
        'class FatstackLimiterIsland {\npublic:'))
    fixture = body if name == 'adaptive' else body.replace('s->island.storageBytes()', '0u').replace('sizeof(s->island.history)', '0u')
    test = stage/'test.cpp'
    test.write_text(hook+'#include "src/Fatstack.cpp"\n'+fixture)
    command = common+flags+[str(test), '-o', str(stage/'test')]
    commands.append(command)
    subprocess.run(command, check=True, capture_output=True)
    result = subprocess.run([str(stage/'test')], check=True, capture_output=True, text=True)
    results[name] = json.loads(result.stdout)
frozen = json.loads((CAMPAIGN/'agents/085/result.json').read_text())['scalar_results']
assert results['adaptive'] == frozen, 'Shared ledger must preserve every worker085 scalar'
write_json(HERE/'results/allocation-replay.json', {
    'status': 'measured', 'commands': commands, 'shared_contracts': 'pass',
    'worker085_all_scalar_records_exact': True,
    'hashes': {'patch': sha256(patch), 'shared_header': sha256(header),
               'original_harness': sha256(CAMPAIGN/'agents/085/test.cpp'),
               'original_report': sha256(CAMPAIGN/'agents/085/result.json'),
               'recipe': sha256(Path(__file__))},
    'limits': ['Private DSP Lab proposal; no shared checkout/pin changed; packaging/full shared suite pending.',
               'Requested C++ heap only, scalar FIR, single-threaded; allocator metadata/direct C/stack/globals excluded.',
               'Legacy source baseline compiled without experimental flags, not released CMSIS binary memory.',
               'Original085 source is a frozen historical snapshot; reusable mechanism now lives in DSP Lab patch.'],
    'cases': results})
print('Shared ledger contracts pass; all12 worker085 scalar records reproduced exactly.')
