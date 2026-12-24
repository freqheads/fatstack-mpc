from pathlib import Path
import json, shutil, subprocess, difflib
import struct
from dsp_lab.provenance import sha256, write_json
A=Path(__file__).resolve().parent; C=A.parents[1]; O=Path('/private/tmp/fatstack-r3-088'); O.mkdir(exist_ok=True)
commands=[]; results=[]; failures=[]; hashes={};patch=[]
for name in ['balanced','contiguous','balanced-contiguous']:
 B=Path('/private/tmp/fatstack-r3-'+name); D=O/name
 for part in ['src','dsp-lab']:shutil.copytree(B/part,D/part,dirs_exist_ok=True)
 H=D/'dsp-lab/src/dsp_lab/include/dsp_lab'
 def edit(p,a,b):
  old=p.read_text();assert a in old,(p,a);new=old.replace(a,b);p.write_text(new);patch.append(''.join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),fromfile=name+'/'+str(p.relative_to(D)),tofile=name+'/'+str(p.relative_to(D)))))
 edit(H/'runtime_cmsis_fir_f32.hpp','    CmsisFirF32()=default;','    template<class V> void inspectSignalState(V&& v) {for(auto& x:state_)v(x);}\n    CmsisFirF32()=default;')
 edit(H/'runtime_fir_f32.hpp','    void configure(const std::vector<float>& coefficients,unsigned factor','    template<class V> void inspectSignalState(V&& v) {for(auto& p:phases_)p.inspectSignalState(v);for(auto& x:scratch_)v(x);}\n    void configure(const std::vector<float>& coefficients,unsigned factor')
 if name!='balanced':
  edit(H/'runtime_sparse_event_decimator.hpp','public:','public:\n template<class V> void inspectSignalState(V&&v){for(auto&x:pending_)v(x);}')
  edit(H/'runtime_bounded_sparse_composition.hpp','public:','public:\n template<class V> void inspectSignalState(V&&v){for(auto&x:base_)v(x);for(auto&x:history_)v(x);linear_.inspectSignalState(v);events_.inspectSignalState(v);}')
 edit(D/'src/LimiterIsland.h','class FatstackLimiterIsland {','class FatstackLimiterIsland {\npublic: // Private diagnostic access, not production API\n size_t probeObserverBad=0,probeObserverFloatOverflow=0,probeObserverWords=0;')
 edit(D/'src/LimiterIsland.h','        static_cast<FatstackLimiterIsland*>(state)->capture(','''        auto* p=static_cast<FatstackLimiterIsland*>(state);for(int n=0;n<count;++n)for(double v:{left[n],right[n],double(knees[n]),gains[n]}){++p->probeObserverWords;p->probeObserverBad+=!std::isfinite(v);p->probeObserverFloatOverflow+=std::isfinite(v)&&std::abs(v)>std::numeric_limits<float>::max();}
        static_cast<FatstackLimiterIsland*>(state)->capture(''')
 edit(D/'src/Fatstack.cpp','private:','public: // Private probe access')
 (D/'probe.cpp').write_text((A/'probe.cpp').read_text().replace('EXTRA_CHECKS','p.sparse[c].inspectSignalState(v);' if name!='balanced' else ''))
 report='balanced.json' if name=='balanced' else 'sparse-contiguous.json' if name=='contiguous' else 'balanced-contiguous.json'
 template=next(c for c in json.loads((C/'coordinator/results'/report).read_text())['commands'] if '-DFATSTACK_ISLAND_AUTO=1' in c and str(B/'src/Fatstack.cpp') in c)
 cmd=[x.replace(str(B),str(D)) for x in template if x not in ['-shared','-dynamiclib']];cmd[cmd.index(str(D/'src/Fatstack.cpp'))]=str(D/'probe.cpp');cmd[cmd.index('-o')+1]=str(D/'probe');commands.append(cmd)
 q=subprocess.run(cmd,capture_output=True,text=True);(D/'build.log').write_text(q.stdout+q.stderr)
 if q.returncode:failures.append(dict(candidate=name,phase='build',stderr=q.stderr));continue
 q=subprocess.run([str(D/'probe'),str(D/'outputs.bin'),str(D/'inputs-double.bin')],capture_output=True,text=True);(D/'stdout.jsonl').write_text(q.stdout);(D/'stderr.txt').write_text(q.stderr)
 try:
  rows=[json.loads(x) for x in q.stdout.splitlines()];results.append(dict(candidate=name,returncode=q.returncode,cases=rows))
  for r in rows:
   bad=r['reset_reference_unequal_words'] or r['event_output']['nan'] or r['event_output']['inf'] or r['tail_output']['nan'] or r['tail_output']['inf']
   if bad:failures.append(dict(candidate=name,phase='output_or_reset_gate',row=r))
   for checkpoint in ['event1','event37','rate_notification','tail4096','reset']:
    if any(p['nan']+p['inf'] for p in r[checkpoint]['paths']):failures.append(dict(candidate=name,phase='allocated_state_nonfinite_checkpoint',scope=r['scope'],kind=r['kind'],checkpoint=checkpoint,expected_direct_invalid_boundary_control=r['scope']=='direct_observer',values=r[checkpoint]))
  words=list(struct.iter_unpack('<I',(D/'outputs.bin').read_bytes())); offset=7*14373*2
  for k,r in enumerate(rows[7:]):
   start=offset+k*20554*2;a=words[start+(20554-8192)*2:start+(20554-4096)*2];b=words[start+(20554-4096)*2:start+20554*2]
   r['reset_reference_differences']=[dict(word=j,recovered_bits=hex(u[0]),fresh_bits=hex(v[0]),recovered=struct.unpack('<f',struct.pack('<I',u[0]))[0],fresh=struct.unpack('<f',struct.pack('<I',v[0]))[0]) for j,(u,v) in enumerate(zip(a,b)) if u!=v]
 except Exception as e:failures.append(dict(candidate=name,phase='parse',error=str(e),stdout=q.stdout,stderr=q.stderr))
 for f in [*D.glob('*.bin'),D/'probe',D/'probe.cpp',*D.joinpath('src').glob('*'),*H.glob('*.hpp')]:
  if f.is_file():hashes[str(f)]=sha256(f)
(A/'instrumentation.patch').write_text(''.join(patch))
write_json(A/'result.json',dict(worker_id='088',question='Special-value checkpoints on BALANCED and contiguous candidates: observer boundary versus public wrapper',kind='bounded_native_instrumented_probe',status='completed' if len(results)==3 else 'blocked',method='Private copy of exact candidate source and shared tree; same actual CMSIS objects and compiler flags; classification visitors only. 7 event kinds through direct capture and actual SDK public processReplacing. Startup2048,event1,event36,rate96000,tail4096,explicitreset,recovery4096/fresh4096. Every output and input retained without trim.',commands=commands,hashes=hashes,scalar_metrics=results,full_failures=failures,conclusion='See README and retained checkpoint rows; finite returned output is assessed independently of allocated internal state and wrapper observer ingress.',limitations=['Bounded native 48k startup to96k notification, selected8x only; no universal proof, fenv/traps, CPU, hardware or listening.','FIR visitors include allocated scratch/padding and inactive paths; counts alone do not establish later output influence.','Core internal states and monotonic queue internals are not visited; actual observer ingress is counted.','Double max is observer-only; wrapper companion is negative Float32 max.','Prior requested round3 coordinator/NEXT_STEPS.md is absent; prior-round plan read instead.'],artifacts=dict(runnable=str(A/'run.py'),stage=str(O),raw_outputs='outputs.bin contains direct startup,event1,event36,tail,recovery,fresh; wrapper also interleaves matched control render calls; exact order in probe.cpp',raw_inputs='inputs-double.bin two Float64 values per processed frame, including repeated control/reference calls')))
print(json.dumps(dict(candidates=len(results),failures=len(failures))))
