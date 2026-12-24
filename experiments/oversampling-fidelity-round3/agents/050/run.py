from pathlib import Path
import json,shutil,subprocess,hashlib,difflib,sys,importlib.util
from types import SimpleNamespace
from dsp_lab.provenance import sha256,write_json
A=Path(__file__).resolve().parent;R=A.parents[3];O=Path('/private/tmp/fatstack-r3-050');P=Path('/private/tmp/fatstack-r3-044');O.mkdir(exist_ok=True)
shutil.copytree(P/'src',O/'src',dirs_exist_ok=True);shutil.copytree(P/'dsp-lab',O/'dsp-lab',dirs_exist_ok=True);H=O/'dsp-lab/src/dsp_lab/include/dsp_lab';patch=[];commands=[];rows=[];fail=[];sdk=[]
def edit(p,subs):
 old=p.read_text();s=old
 for a,b in subs:
  assert a in s,(p,a);s=s.replace(a,b)
 p.write_text(s);patch.append(''.join(difflib.unified_diff(old.splitlines(True),s.splitlines(True),fromfile='a/'+p.name,tofile='b/'+p.name)))
edit(H/'runtime_bounded_sparse_composition.hpp',[
 (' static void push(std::vector<float>&v,float x){for(size_t j=v.size()-1;j;--j)v[j]=v[j-1];v[0]=x;}\n',''),
 (' static float dot(const std::vector<float>&a,const std::vector<float>&b){float y=0;for(size_t j=0;j<a.size();++j)y+=a[j]*b[j];return y;}\n',''),
 ('#include <cmath>','#include <cmath>\n#include "runtime_cmsis_fir_f32.hpp"'),
 ('std::vector<float>d_,g_,base_,history_;','std::vector<float>d_,g_,base_,history_;CmsisFirF32 linear_;size_t baseHead_=0,historyHead_=0;'),
 ('events_.configure(d,f);reset();','events_.configure(d,f);linear_.configure(g,64);reset();'),
 ('std::copy(o.base_.begin()','if(!linear_.copySignalStateFrom(o.linear_))return false;baseHead_=o.baseHead_;historyHead_=o.historyHead_;std::copy(o.base_.begin()'),
 ('void reset(){','bool prepareLinear(const float* input,float* output,size_t count){return linear_.process(input,output,count);}\n void reset(){linear_.reset();baseHead_=historyHead_=0;'),
 ('float process(float x,const float*up,const float*clipped,float maximum){','float processPrepared(float x,const float*up,const float*clipped,float maximum,float prepared){'),
 ('push(base_,x);','baseHead_=(baseHead_+base_.size()-1)%base_.size();base_[baseHead_]=x;'),
 ('std::isfinite(base_[j])&&std::abs(base_[j])','std::isfinite(base_[(baseHead_+j)%base_.size()])&&std::abs(base_[(baseHead_+j)%base_.size()])'),
 ('linear=dot(base_,g_);','linear=prepared;'),
 ('push(history_,clipped[p]);','historyHead_=(historyHead_+history_.size()-1)%history_.size();history_[historyHead_]=clipped[p];'),
 ('y=dot(history_,d_);','y=0;for(size_t j=0;j<d_.size();++j)y+=history_[(historyHead_+j)%history_.size()]*d_[j];')])
edit(O/'src/LimiterIsland.h',[
 ('else for(int n=0;n<count;++n){auto& b=sparse[c];','else {std::array<float,64> linear{};sparse[c].prepareLinear(in.data(),linear.data(),size_t(count));for(int n=0;n<count;++n){auto& b=sparse[c];'),
 ('b.process(in[n],unclipped.data()+n*factor,hi.data()+n*factor,8.f)','b.processPrepared(in[n],unclipped.data()+n*factor,hi.data()+n*factor,8.f,linear[n])'),
 ('sparseWork[j]+=after[j]-before[j];}','sparseWork[j]+=after[j]-before[j];}}')])
(A/'candidate.patch').write_text(''.join(patch))
try:
 data=json.load(open(R/'experiments/oversampling-fidelity-round3/agents/044/result.json'))
 for original in data['commands']:
  cmd=[v.replace(str(P),str(O)) for v in original]
  if any(v.endswith('sdk-test.cpp') for v in cmd):
   (O/'sdk-test.cpp').write_text((P/'sdk-test.cpp').read_text().replace(str(P),str(O)))
  commands.append(cmd);q=subprocess.run(cmd,capture_output=True,text=True);assert q.returncode==0,q.stderr
  if '-dynamiclib' not in cmd:
   q=subprocess.run([cmd[cmd.index('-o')+1]],capture_output=True,text=True);sdk.append(dict(returncode=q.returncode,stdout=q.stdout,stderr=q.stderr));assert q.returncode==0,q.stderr
 sys.path.insert(0,str(R/'experiments/adaptive-oversampling'));import run_study as study
 spec=importlib.util.spec_from_file_location('fixtures',R/'experiments/adaptive-ceiling-swarm/agents/002/benchmark.py');recipe=importlib.util.module_from_spec(spec);spec.loader.exec_module(recipe)
 for w in ['quiet_bass','busy_transients','quiet_to_hot','silence_wake','mono_hot']:
  x,controls=recipe.workload(w,48000)
  for f in ['1x','2x','4x','8x']:
   args=SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=P/'adaptive.dylib');ref,_=study.render(args,x,48000,128,controls,f,True);args.plugin=O/'adaptive.dylib';y,trace=study.render(args,x,48000,128,controls,f,True)
   m=study.score(ref,y,48000);row=dict(workload=w,factor=f,input_sha256=hashlib.sha256(x.tobytes()).hexdigest(),controls=controls,parent_metrics=m,trace=trace);rows.append(row)
   if m['unequal_float_words']:fail.append(dict(gate='exact_words',workload=w,factor=f,metrics=m))
   if not m['screen_pass']:fail.append(dict(gate='engineering',workload=w,factor=f,metrics=m))
 status='built_and_screened'
except Exception as e:status='blocked';fail.append(dict(error=str(e)))
write_json(A/'result.json',dict(worker_id='050',question='Block CMSIS G65 and circular clipped history preserving blocked U and sparse chronology',kind='private_runtime_change',status=status,method='Prepared CMSIS G65 batch per original Path render; sequential admission/drain/event processing; circular base and clipped histories; original direct D order. Generic private DSP Lab API.',commands=commands,hashes={str(p):sha256(p) for p in [Path(__file__),O/'src/LimiterIsland.h',H/'runtime_bounded_sparse_composition.hpp',*O.glob('*.dylib')]},scalar_metrics=rows,sdk_tests=sdk,full_failures=fail,conclusion='Engineering screen and numerical differences are retained; no CPU claim.',limitations=['Native only; no timing/device/listening or quality-over1x qualification.','Prepared linear filter computes every input even when fallback discards it; no scalar G shadow remains.','Eligibility remains bounded full scan; modulo indexing cost requires root timing.','G uses CMSIS accumulation; intentionally nonexact.','Generic API maximum batch64; caller must prepare exactly each sequential input batch once before processPrepared.'],artifacts=dict(runnable=str(Path(__file__)),stage=str(O),shared_tree=str(O/'dsp-lab'))))
print(status,len(rows),len(fail),sdk)
