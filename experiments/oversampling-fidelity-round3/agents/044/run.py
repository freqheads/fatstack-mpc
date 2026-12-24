from pathlib import Path
import hashlib,json,shutil,difflib,subprocess,sys,importlib.util
from types import SimpleNamespace
from dsp_lab.provenance import sha256,write_json
A=Path(__file__).resolve().parent;ROOT=A.parents[3];O=Path('/private/tmp/fatstack-r3-044');P=Path('/private/tmp/fatstack-r3-guardband');S=Path('/private/tmp/fatstack-r3-043/dsp-lab');commands=[];tests=[];rows=[];fail=[]
O.mkdir(exist_ok=True);shutil.copytree(P/'src',O/'src',dirs_exist_ok=True);shutil.copytree(Path('/private/tmp/fatstack-r3-vector-hermite/dsp-lab'),O/'dsp-lab',dirs_exist_ok=True);shutil.copytree(S,O/'dsp-lab',dirs_exist_ok=True);H=O/'dsp-lab/src/dsp_lab/include/dsp_lab';patch=''
for name,needle,addition in [
('runtime_sparse_event_decimator.hpp',' void reset()', ''' bool copySignalStateFrom(const SparseEventDecimator& o){if(b_.empty()||f_!=o.f_||b_!=o.b_||pending_.size()!=o.pending_.size())return false;std::copy(o.pending_.begin(),o.pending_.end(),pending_.begin());t_=o.t_;return true;}\n'''),
('runtime_bounded_sparse_composition.hpp',' void reset()', ''' bool copySignalStateFrom(const BoundedSparseComposition& o){if(d_.empty()||f_!=o.f_||uSupport_!=o.uSupport_||d_!=o.d_||g_!=o.g_)return false;if(!events_.copySignalStateFrom(o.events_))return false;std::copy(o.base_.begin(),o.base_.end(),base_.begin());std::copy(o.history_.begin(),o.history_.end(),history_.begin());drain_=o.drain_;return true;}\n''')]:
 p=H/name;old=p.read_text();new=old.replace(needle,addition+needle);p.write_text(new);patch+=''.join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),fromfile='a/'+name,tofile='b/'+name))
(A/'dsp-lab.patch').write_text(patch)
p=O/'src/LimiterIsland.h';old=p.read_text();s=old.replace('#include <cstring>','#include <cstring>\n#include <dsp_lab/runtime_bounded_sparse_composition.hpp>')
s=s.replace('std::array<Kernel,2> down,fused;','std::array<Kernel,2> down,fused;\n        std::array<dsp_lab::runtime::BoundedSparseComposition,2> sparse;\n        std::uint64_t upSamples=0,clipSamples=0,copiedSamples=0,directSamples=0;\n        std::array<std::uint64_t,9> sparseWork{};')
s=s.replace('for(int c=0;c<2;++c)fused[c].configure(g,64);','for(int c=0;c<2;++c){fused[c].configure(g,64);sparse[c].configure(down32,g,unsigned(f),unsigned((up32.size()+f-1)/f));}')
s=s.replace('up[c].reset();down[c].reset();fused[c].reset();','up[c].reset();down[c].reset();fused[c].reset();sparse[c].reset();')
s=s.replace('(up[1].copySignalStateFrom(up[0])&&down[1].copySignalStateFrom(down[0]))','(up[1].copySignalStateFrom(up[0])&&(factor==2?down[1].copySignalStateFrom(down[0]):sparse[1].copySignalStateFrom(sparse[0])))')
s=s.replace('if(copied){sharedFrames+=count;','if(copied){sharedFrames+=count;copiedSamples+=count;')
s=s.replace('up[c].process(in.data(),hi.data(),std::size_t(count));','up[c].process(in.data(),hi.data(),std::size_t(count));upSamples+=count*factor;\n                const auto unclipped=hi;clipSamples+=count*factor;')
s=s.replace('down[c].process(hi.data(),output[c].data(),std::size_t(count*factor));','if(factor==2){down[c].process(hi.data(),output[c].data(),std::size_t(count*factor));directSamples+=count*factor;}\n                else for(int n=0;n<count;++n){auto& b=sparse[c];const std::uint64_t before[]={b.baseMAC,b.directMAC,b.fallback,b.frames,b.admittedFallback,b.omitted,b.drainFrames,b.eventMAC(),b.eventCount()};output[c][n]=b.process(in[n],unclipped.data()+n*factor,hi.data()+n*factor,8.f);const std::uint64_t after[]={b.baseMAC,b.directMAC,b.fallback,b.frames,b.admittedFallback,b.omitted,b.drainFrames,b.eventMAC(),b.eventCount()};for(int j=0;j<9;++j)sparseWork[j]+=after[j]-before[j];}')
s=s.replace('    void reserve(int capacity)', '    void physicalWork(std::uint64_t* v)const{for(int j=0;j<13;++j)v[j]=0;for(const auto& p:paths){v[0]+=p.upSamples;v[1]+=p.clipSamples;v[2]+=p.directSamples;v[3]+=p.copiedSamples;for(int j=0;j<9;++j)v[4+j]+=p.sparseWork[j];}}\n    void reserve(int capacity)')
p.write_text(s);core=O/'src/Fatstack.cpp';cs=core.read_text();cs=cs.replace('    void copyIslandCounters(', '    void copyPhysicalWork(std::uint64_t* v)const{island.physicalWork(v); }\n    void copyIslandCounters(');core.write_text(cs);(A/'path.patch').write_text(''.join(difflib.unified_diff(old.splitlines(True),s.splitlines(True),fromfile='a/LimiterIsland.h',tofile='b/LimiterIsland.h')))
try:
 parent=json.load(open(ROOT/'experiments/oversampling-fidelity-round3/coordinator/results/guardband-integration.json'))
 for original in parent['commands']:
  cmd=[]
  for v in original:
   if v.startswith('-I') and '/dsp-lab/' in v:continue
   if v.endswith('/sdk-test.cpp'):
    q=O/'sdk-test.cpp';qt=Path(v).read_text().replace(str(P)+'/',str(O)+'/');qt=qt.replace(' assert(adaptive.monoSharedFrames()>0);', ' std::uint64_t physical[13];adaptive.copyPhysicalWork(physical);std::cerr<<\"physical_work=\";for(auto n:physical)std::cerr<<n<<\",\";std::cerr<<\"\\n\";\n assert(adaptive.monoSharedFrames()>0);');q.write_text(qt);v=str(q)
   else:v=v.replace(str(P)+'/',str(O)+'/')
   cmd.append(v)
  cmd.insert(1,'-I'+str(H.parent));commands.append(cmd);r=subprocess.run(cmd,capture_output=True,text=True);assert r.returncode==0,r.stderr
  if '-dynamiclib' not in cmd:
   r=subprocess.run([cmd[cmd.index('-o')+1]],capture_output=True,text=True);tests.append(dict(returncode=r.returncode,stdout=r.stdout,stderr=r.stderr));assert r.returncode==0,r.stderr
 sys.path.insert(0,str(ROOT/'experiments/adaptive-oversampling'));import run_study as study
 spec=importlib.util.spec_from_file_location('fixtures',ROOT/'experiments/adaptive-ceiling-swarm/agents/002/benchmark.py');recipe=importlib.util.module_from_spec(spec);spec.loader.exec_module(recipe)
 for w in ['quiet_bass','busy_transients','quiet_to_hot','silence_wake']:
  x,controls=recipe.workload(w,48000)
  for f in ['1x','2x','4x','8x']:
   args=SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=P/'adaptive.dylib');ref,_=study.render(args,x,48000,128,controls,f,True);args.plugin=O/'adaptive.dylib';y,trace=study.render(args,x,48000,128,controls,f,True);args.plugin=O/'fixed.dylib';fixed,_=study.render(args,x,48000,128,controls,f,True)
   row=dict(input_sha256=hashlib.sha256(x.tobytes()).hexdigest(),controls=controls,workload=w,factor=f,parent_metrics=study.score(ref,y,48000),own_fixed_metrics=study.score(fixed,y,48000),trace=trace);rows.append(row)
   if row['parent_metrics']['unequal_float_words']:fail.append(dict(gate='exact_words',workload=w,factor=f,unequal=row['parent_metrics']['unequal_float_words'],residual_peak_dbfs=row['parent_metrics']['residual_peak_dbfs']))
   if not row['parent_metrics']['screen_pass']:fail.append(dict(gate='engineering',row=row))
 status='built_and_screened'
except Exception as e:
 status='blocked';fail.append(dict(error=str(e)))
write_json(A/'result.json',dict(worker_id='044',question='Actual Path/SDK integration of043 sparse composition',kind='private_full_plugin_integration',status=status,method='Actual existing parent core and SDK; CMSIS U, Hermite clip, G65+sparse D4/8; direct CMSIS D2. No fitted gain/delay, no timing.',commands=commands,hashes={str(p):sha256(p)for p in [Path(__file__),O/'src/LimiterIsland.h',*H.glob('runtime_*sparse*.hpp'),*O.glob('*.dylib')]},scalar_metrics=rows,sdk_tests=tests,full_failures=fail,conclusion='Bounded integration artifact only; exact non-equivalence retained separately from engineering screens.',limitations=['No CPU/device/listening/fidelity-over1x qualification.','043 stage maximum4.112720489501953e-06 is nonexact; full-plugin numerical errors separately recorded.','physicalWork reports lifetime physical U/clip/direct/copy and sparse MAC/fallback/frame/admission/omission/drain/event work, including warm replays; existing exported route telemetry remains logical. Fused linear and upstream cost not included by this new counter.','No exhaustive live warm/reset/mono-divergence/factor/Output/AG coverage; SDK fixture covers legacy chunks, ceiling changes and mono sharing.','Copied histories exclude counters intentionally; signal-state copy is allocation free with compatible configured coefficients.','Source keeps parent core cadence/Output/state mappings and default compiled-out source; no independent default binary equality test.'],artifacts=dict(runnable=str(Path(__file__)),private_shared_tree=str(O/'dsp-lab'),stage=str(O))))
print(status,len(rows),len(fail),tests)
