"""Correctness-only detector isolation; deliberately performs no timings."""
from pathlib import Path
import subprocess, json, shutil, sys
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256,write_json
root=Path(__file__).resolve().parents[4]; here=Path(__file__).resolve().parent
stage=Path('/private/tmp/fatstack-swarm-080');stage.mkdir(exist_ok=True)
source=Path('/private/tmp/fatstack-swarm-003/LimiterIsland.h'); original=source.read_text()
fields='public: bool suppliedLinear=false,lastLinear=false; std::uint64_t historyVisits=0,currentVisits=0; private:\n'
base=original.replace('    void warm(int target) {', fields+'    void warm(int target) {')
base=base.replace('const auto& f=history[(cursor-back)&127];','++historyVisits;const auto& f=history[(cursor-back)&127];')
base=base.replace('for(int n=0;n<count;++n){peak=', 'for(int n=0;n<count;++n){++currentVisits;peak=')
base=base.replace('        safeFrames=linear?', '        lastLinear=linear;\n        safeFrames=linear?')
start=base.index('        double peak=0;float knee=1;');end=base.index('        lastLinear=linear;',start)
replay=base[:start]+'        const bool linear=suppliedLinear;\n'+base[end:]
cached=base.replace('        double peak=0;float knee=1;', '        const bool rescan=(certificateCalls++%8)==0;\n        double peak=rescan?0:certificatePeak;float knee=rescan?1:certificateKnee;')
cached=cached.replace('        for(std::uint64_t back=1;', '        if(rescan) for(std::uint64_t back=1;')
cached=cached.replace('        const bool linear=', '        certificatePeak=peak;certificateKnee=knee;\n        const bool linear=')
cached=cached.replace(fields, fields+'    unsigned certificateCalls=0;double certificatePeak=0;float certificateKnee=1;\n')
for name,text in [('Baseline',base),('Replay',replay),('Cached',cached)]:
 (stage/(name+'.h')).write_text(text.replace('FatstackLimiterIsland',name))
for name in ['DynamicsMath.h','FastApproxMath.h']:shutil.copy(source.parent/name,stage/name)
cmd=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(get_include()),'-I'+str(stage),str(here/'test.cpp'),'-o',str(stage/'test')]
subprocess.run(cmd,check=True)
evidence=json.loads(subprocess.check_output([str(stage/'test')],text=True))
write_json(here/'result.json',dict(worker_id='080',question='Isolate detector scanning from unchanged routing/render work without subtracting timings',kind='experiment',status='implemented_and_tested',method='Stage actual003 class into instrumented baseline,022 cached-history policy, and externally replayed baseline certificate predicate. Each capture feeds baseline lastLinear into replay before processing. Compare full stereo Float words and seven routing counters. No clocks invoked.',commands=['/private/tmp/fatstack-1.3-release-venv/bin/python experiments/adaptive-ceiling-swarm/agents/080/run.py'],hashes={str(p):sha256(p) for p in [source,here/'run.py',here/'test.cpp',stage/'Baseline.h',stage/'Replay.h',stage/'Cached.h',stage/'test']},scalar_results=evidence,conclusions=['Replay removes certificate scans while retaining identical actual render/routing behavior on tested stream. This provides a detector-isolation correctness control, not a shipping optimization.','Cached variant operation counts are diagnostic; output/route divergence is reported rather than hidden.','Future serial002 benchmark should measure full independent variants using DSP Lab paired_order/summarize_pairs; do not subtract unrelated whole-plugin timings.'],limits=['No CPU timings or improvement claim; root Auto/fixed1x1.57–3.40x remains unmet.','Replay decision acquisition cost excluded by design; cannot represent deployable total plugin CPU.','Class-level native scalar only, not complete plugin, hardware or listening acceptance.','Finite synthetic nonmusical inputs; no nonfinite/control automation gate.','023 extrema queue is not integrated here;022 cached mechanism only.','Generated private headers require existing003 source; hashes freeze dependency.']))
print(json.dumps(evidence))
