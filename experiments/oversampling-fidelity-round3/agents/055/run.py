from pathlib import Path
import json,shutil,subprocess,difflib,sys
from dsp_lab.provenance import sha256,write_json
A=Path(__file__).resolve().parent;R=A.parents[3];O=Path('/private/tmp/fatstack-r3-055');O.mkdir(exist_ok=True)
commands=[];hashes={};patch=[];results=[];fail=[]
for name,base in [('balanced','/private/tmp/fatstack-r3-balanced'),('sparse050','/private/tmp/fatstack-r3-050')]:
 B=Path(base);D=O/name;shutil.copytree(B/'src',D/'src',dirs_exist_ok=True);shutil.copytree(B/'dsp-lab',D/'dsp-lab',dirs_exist_ok=True);H=D/'dsp-lab/src/dsp_lab/include/dsp_lab'
 def edit(p,a,b):
  old=p.read_text();assert a in old,(p,a);s=old.replace(a,b);p.write_text(s);patch.append(''.join(difflib.unified_diff(old.splitlines(True),s.splitlines(True),fromfile=str(p.relative_to(D)),tofile=str(p.relative_to(D)))))
 edit(H/'runtime_cmsis_fir_f32.hpp','    CmsisFirF32()=default;','    template<class V> void inspectSignalState(V&& v) {for(auto& x:state_)v(x);}\n    CmsisFirF32()=default;')
 edit(H/'runtime_fir_f32.hpp','    void configure(const std::vector<float>& coefficients,unsigned factor','    template<class V> void inspectSignalState(V&& v) {for(auto& p:phases_)p.inspectSignalState(v);for(auto& x:scratch_)v(x);}\n    void configure(const std::vector<float>& coefficients,unsigned factor')
 if name=='sparse050':
  edit(H/'runtime_sparse_event_decimator.hpp','public:','public:\n template<class V> void inspectSignalState(V&&v){for(auto&x:pending_)v(x);}')
  edit(H/'runtime_bounded_sparse_composition.hpp','public:','public:\n template<class V> void inspectSignalState(V&&v){for(auto&x:base_)v(x);for(auto&x:history_)v(x);linear_.inspectSignalState(v);events_.inspectSignalState(v);}')
 edit(D/'src/LimiterIsland.h','class FatstackLimiterIsland {','class FatstackLimiterIsland {\npublic: // private probe access only')
 p=A/'probe.cpp';source=p.read_text().replace('EXTRA_CHECKS','p.fused[c].inspectSignalState(v);p.sparse[c].inspectSignalState(v);' if name=='sparse050' else '')
 (D/'probe.cpp').write_text(source)
 template=json.load(open(R/'experiments/oversampling-fidelity-round3/coordinator/results/balanced.json'))['commands'][2]
 cmd=[x.replace(base,str(D)).replace('/private/tmp/fatstack-r3-balanced',str(D)) for x in template]
 cmd=[x for x in cmd if x not in ['-shared','-dynamiclib']];cmd[cmd.index(str(D/'src/Fatstack.cpp'))]=str(D/'probe.cpp');cmd[cmd.index('-o')+1]=str(D/'probe');commands.append(cmd)
 q=subprocess.run(cmd,capture_output=True,text=True);(D/'build.log').write_text(q.stdout+q.stderr)
 if q.returncode:fail.append(dict(candidate=name,build=q.stderr));continue
 q=subprocess.run([str(D/'probe'),str(D/'outputs.bin')],capture_output=True,text=True);(D/'stdout.json').write_text(q.stdout);(D/'stderr.txt').write_text(q.stderr)
 try:results.append(dict(candidate=name,returncode=q.returncode,**json.loads(q.stdout)))
 except Exception:fail.append(dict(candidate=name,stdout=q.stdout,stderr=q.stderr))
 for f in [D/'probe',D/'probe.cpp',D/'outputs.bin',D/'src/LimiterIsland.h',*H.glob('*.hpp')]:hashes[str(f)]=sha256(f)
(A/'instrumentation.patch').write_text(''.join(patch))
write_json(A/'result.json',dict(worker_id='055',question='Reset/rate-change after nonfinite recovery on actual balanced and sparse050',kind='native_instrumented_falsification',status='completed' if len(results)==2 else 'blocked',method='Actual staged limiter island with unchanged arithmetic; mutable private DSP Lab diagnostic visitors count nonfinite state. Full startup, injected events and tails retained binary; reset compared to fresh rate-matched island; deliberate down-FIR poison is negative control.',commands=commands,hashes=hashes,scalar_metrics=results,full_failures=fail,conclusion='See candidate rows: nonfinite boundary injection and deliberate internal poison are distinct from wrapper sanitization. Reset is compared exactly; rateChanged alone is not assumed to clear state.',limitations=['Island observer boundary only, not complete wrapper recovery proof. Wrapper input sanitization is not bypassed in production.','No fenv/trap equivalence, CPU, hardware, listening or universal equality claim.','Visitor covers FIR state/scratch, sparse pending/base/history, island history and caches; monotonic queue internals and commonCore are outside this bounded probe.','Direct invalid island input is a falsification probe, not evidence wrapper supplies invalid data.','Reset does not clear path output cache, which is overwritten before use; counted separately.'],artifacts=dict(runnable=str(A/'run.py'),stage=str(O),complete_outputs='each candidate outputs.bin, raw stereo float32 contiguous phases')))
print(json.dumps(results,indent=2))
