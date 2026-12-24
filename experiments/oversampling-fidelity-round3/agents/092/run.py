from pathlib import Path
import json,sys,subprocess,shutil,difflib
A=Path(__file__).resolve().parent; R=A.parents[3]; W=Path('/private/tmp/fatstack-r3-092');W.mkdir(exist_ok=True)
sys.path.insert(0,'/private/tmp/fatstack-r3-balanced-contiguous/dsp-lab/src')
from dsp_lab.provenance import sha256,write_json
names='fir_calls fir_inputs fir_outputs fir_nominal_macs fir_history_copy_model_bytes sparse_base_mirror_writes sparse_hi_mirror_writes sparse_event_push sparse_nonzero_events sparse_event_macs sparse_direct_macs hermite_block_inputs hermite_vector_groups hermite_vector_polynomial_lanes hermite_scalar_tanh lut_scalar_tanh detector_frames detector_history_visits history_frame_writes replay_base_frames fade_frames native_scalar_values path_channel_frames up_high_samples down_high_samples fused_base_samples'.split()
header='#pragma once\n#include <cstdint>\nnamespace r92 { enum Key {'+','.join(names)+', END}; inline std::uint64_t v[END]{};inline void add(Key k,std::uint64_t n=1){v[k]+=n;}inline void clear(){for(auto& x:v)x=0;}}\n'
(A/'runtime_operation_counters.hpp').write_text(header)
base=json.load(open(R/'experiments/oversampling-fidelity-round3/agents/065/result.json'))['commands'][0]
commands=[];hashes={};rows=[];patch=[];failures=[]
for name in ['contiguous','balanced-contiguous']:
 root=Path('/private/tmp/fatstack-r3-'+name)
 for enabled in [False,True]:
  dst=W/(name+('-trace' if enabled else '-plain'));shutil.copytree(root/'src',dst/'src',dirs_exist_ok=True);shutil.copytree(root/'dsp-lab',dst/'dsp-lab',dirs_exist_ok=True);H=dst/'dsp-lab/src/dsp_lab/include/dsp_lab';(H/'runtime_operation_counters.hpp').write_text(header)
  def edit(p,subs):
   old=p.read_text();s=old
   for a,b in subs:
    if a not in s:raise ValueError((str(p),a))
    s=s.replace(a,b)
   p.write_text(s)
   if enabled:patch.append(''.join(difflib.unified_diff(old.splitlines(True),s.splitlines(True),fromfile=name+'/'+p.name,tofile=name+'/'+p.name)))
  if enabled:
   edit(H/'runtime_cmsis_fir_f32.hpp',[('#pragma once','#pragma once\n#include "runtime_operation_counters.hpp"'),('if(stride_==1)arm_fir_f32','r92::add(r92::fir_calls);r92::add(r92::fir_inputs,count);r92::add(r92::fir_outputs,count/stride_);r92::add(r92::fir_nominal_macs,(count/stride_)*(reversed_.size()-4));r92::add(r92::fir_history_copy_model_bytes,(reversed_.size()-5)*sizeof(float));if(stride_==1)arm_fir_f32')])
   edit(H/'runtime_bounded_sparse_composition.hpp',[('float processPrepared(float x,','float processPrepared(float x,'),('const auto next=baseHead_', 'r92::add(r92::sparse_base_mirror_writes,2);const auto next=baseHead_'),('historyHead_=historyHead_?', 'r92::add(r92::sparse_hi_mirror_writes,2);historyHead_=historyHead_?'),('directMAC+=d_.size();','r92::add(r92::sparse_direct_macs,d_.size());directMAC+=d_.size();')])
   edit(H/'runtime_sparse_event_decimator.hpp',[('#pragma once','#pragma once\n#include "runtime_operation_counters.hpp"'),('if(residual!=0){++events_;','r92::add(r92::sparse_event_push);if(residual!=0){r92::add(r92::sparse_nonzero_events);++events_;'),('macs_+=c.size();','r92::add(r92::sparse_event_macs,c.size());macs_+=c.size();')])
   edit(H/'runtime_hermite_tanh_block.hpp',[('#pragma once','#pragma once\n#include "runtime_operation_counters.hpp"'),('const float x=std::abs(input);','r92::add(r92::hermite_scalar_tanh);const float x=std::abs(input);'),('knee=std::isfinite(knee)?','r92::add(r92::hermite_block_inputs,count);knee=std::isfinite(knee)?'),('auto input=vld1q_f32(values+i);','r92::add(r92::hermite_vector_groups);auto input=vld1q_f32(values+i);'),('auto above=vdivq_f32','r92::add(r92::hermite_vector_polynomial_lanes,4);auto above=vdivq_f32')])
   edit(H/'runtime_tanh_lut.hpp',[('#pragma once','#pragma once\n#include "runtime_operation_counters.hpp"'),('float x=std::abs(input);','r92::add(r92::lut_scalar_tanh);float x=std::abs(input);')])
   subs=[('            // Both channels use','            // Both channels use'),('for(int c=0;c<2;++c){\n                if(c==1', 'for(int c=0;c<2;++c){\n                if(c==1'),('std::array<float,64> in{};', 'r92::add(r92::path_channel_frames,count);std::array<float,64> in{};'),('up[c].process(in.data(),hi.data(),std::size_t(count));','r92::add(r92::up_high_samples,count*factor);up[c].process(in.data(),hi.data(),std::size_t(count));'),('down[c].process(hi.data(),output[c].data(),std::size_t(count*factor));','r92::add(r92::down_high_samples,count*factor);down[c].process(hi.data(),output[c].data(),std::size_t(count*factor));'),('path.render(history,first,int(cursor-first));','r92::add(r92::replay_base_frames,cursor-first);path.render(history,first,int(cursor-first));'),('const double clipped=delayed.active?', 'r92::add(r92::native_scalar_values);const double clipped=delayed.active?'),('for(int n=0;n<count;++n){auto& f=history[','r92::add(r92::history_frame_writes,count);for(int n=0;n<count;++n){auto& f=history['),('if(remaining)--remaining;','if(remaining){r92::add(r92::fade_frames);--remaining;}')]
   if name=='contiguous':subs += [('fused[c].process(in.data(),output[c].data(),std::size_t(count));','r92::add(r92::fused_base_samples,count);fused[c].process(in.data(),output[c].data(),std::size_t(count));'),('double peak=0;float knee=1;','r92::add(r92::detector_frames,count);double peak=0;float knee=1;'),('++back){const auto& f=', '++back){r92::add(r92::detector_history_visits);const auto& f=')]
   else:subs += [('Observation observeFrame(double left,double right,float kneeValue){','Observation observeFrame(double left,double right,float kneeValue){r92::add(r92::detector_frames);'),('for(auto t=first;t<cursor;++t){const auto& f=', 'for(auto t=first;t<cursor;++t){r92::add(r92::detector_history_visits);const auto& f='),('for(auto t=cursor-80;t<cursor;++t){const auto& f=', 'for(auto t=cursor-80;t<cursor;++t){r92::add(r92::detector_history_visits);const auto& f=')]
   edit(dst/'src/LimiterIsland.h',subs)
  probe='''#include <cstdio>
#include <iostream>
#include <cmath>
#include <string>
#include <dsp_lab/runtime_operation_counters.hpp>
#include SOURCE092
void dump(){std::cout<<"[";for(int j=0;j<r92::END;++j)std::cout<<(j?",":"")<<r92::v[j];std::cout<<"]";}
int main(int argc,char**argv){
// Deterministic independent counter controls: rejected FIR calls perform no work.
dsp_lab::runtime::CmsisFirF32 fir;fir.configure({1,2,3},8);float in[8]={1,2,3,4},out[8]{};r92::clear();fir.process(nullptr,out,1);fir.process(in,out,0);fir.process(in,out,9);std::cout<<"{\\"control\\":\\"fir_rejected\\",\\"counts\\":";dump();std::cout<<"}\\n";r92::clear();fir.process(in,out,4);std::cout<<"{\\"control\\":\\"fir_four\\",\\"counts\\":";dump();std::cout<<"}\\n";
float q[8]={0,0,0,0,0,0,0,0};r92::clear();fatstackHermiteBlock.softClip(q,8,.93f);std::cout<<"{\\"control\\":\\"quiet_tanh8\\",\\"counts\\":";dump();std::cout<<"}\\n";float hot[8]={2,2,2,2,0,0,0,0};r92::clear();fatstackHermiteBlock.softClip(hot,8,.93f);std::cout<<"{\\"control\\":\\"hot_tanh4\\",\\"counts\\":";dump();std::cout<<"}\\n";
dsp_lab::runtime::SparseEventDecimator ev;ev.configure({1,2,3,4,5},2);r92::clear();float v;ev.push(1,v);ev.push(0,v);ev.push(2,v);ev.push(3,v);std::cout<<"{\\"control\\":\\"events4\\",\\"counts\\":";dump();std::cout<<"}\\n";
FatstackLimiterIsland x;x.prepare(64,48000);FILE* output=fopen(argv[1],"wb");FILE* input=fopen((std::string(argv[1])+".input").c_str(),"wb");struct E{const char*name;int cap,n;double amp;};E es[]={{"cold_quiet8",3,128,.0001},{"hot_wake8",3,256,2},{"quiet_hold8",3,12000,.0001},{"fade8",3,128,.0001},{"cap2",1,128,.0001},{"quiet2",1,13000,.0001},{"hot2",1,128,2},{"cap4_hot",2,128,2},{"quiet4",2,13000,.0001},{"native1",0,256,2},{"cap8_hot",3,256,2},{"quiet8_final",3,13000,.0001}};unsigned long t=0;for(auto e:es){r92::clear();unsigned long long b[7]{},a[7]{};x.counters(reinterpret_cast<std::uint64_t*>(b));for(int i=0;i<e.n;++i,++t){x.begin(e.cap);double l=e.amp*std::sin(t*.137),r=-.73*l,g=1;float k=.93f,z=0;x.capture(&l,&r,&k,&z,&z,&g,true,false,1);float o[2];float*dst[]={o,o+1};x.copy(dst,1);fwrite(o,4,2,output);fwrite(&l,8,1,input);fwrite(&r,8,1,input);}x.counters(reinterpret_cast<std::uint64_t*>(a));std::cout<<"{\\"event\\":\\""<<e.name<<"\\",\\"n\\":"<<e.n<<",\\"cap\\":"<<e.cap<<",\\"selected\\":[";for(int j=0;j<7;++j)std::cout<<(j?",":"")<<a[j]-b[j];std::cout<<"],\\"counts\\":";dump();std::cout<<"}\\n";}fclose(output);fclose(input);}
'''
  (dst/'probe.cpp').write_text(probe)
  cmd=[]
  for arg in base:
   if arg.startswith('-DSOURCE065='):arg='-DSOURCE092="'+str(dst/'src/Fatstack.cpp')+'"'
   elif arg.startswith('-I/private/tmp/fatstack-r3-balanced/dsp-lab'):arg='-I'+str(dst/'dsp-lab/src/dsp_lab/include')
   elif arg.endswith('/agents/065/probe.cpp'):arg=str(dst/'probe.cpp')
   elif arg.endswith('/balanced-plain/probe'):arg=str(dst/'probe')
   cmd.append(arg)
  commands.append(cmd);p=subprocess.run(cmd,capture_output=True,text=True);(dst/'build.log').write_text(p.stdout+p.stderr)
  if p.returncode:failures.append({'variant':dst.name,'build':p.stderr});continue
  cmd=[str(dst/'probe'),str(dst/'record.f32')];commands.append(cmd);p=subprocess.run(cmd,capture_output=True,text=True);(dst/'raw.jsonl').write_text(p.stdout);data=[json.loads(l)for l in p.stdout.splitlines()];(A/(dst.name+'.json')).write_text(json.dumps(data,indent=2)+'\n');rows.append({'variant':dst.name,'exit':p.returncode,'records':data});
  for f in [dst/'probe',dst/'record.f32',dst/'record.f32.input',dst/'probe.cpp',dst/'raw.jsonl',*(dst/'src').glob('*'),*H.rglob('*.hpp')]:
   if f.is_file():hashes[str(f)]=sha256(f)
(A/'instrumentation.patch').write_text(''.join(patch))
checks=[];negative=[]
for name in ['contiguous','balanced-contiguous']:
 plain=W/(name+'-plain');trace=W/(name+'-trace');checks.append({'name':name,'audio_exact':(plain/'record.f32').read_bytes()==(trace/'record.f32').read_bytes(),'input_exact':(plain/'record.f32.input').read_bytes()==(trace/'record.f32.input').read_bytes()})
 data=next(x['records']for x in rows if x['variant']==name+'-trace')
 expected={'fir_rejected':{},'fir_four':{'fir_calls':1,'fir_inputs':4,'fir_outputs':4,'fir_nominal_macs':12,'fir_history_copy_model_bytes':8},'quiet_tanh8':{'hermite_block_inputs':8,'hermite_vector_groups':2},'hot_tanh4':{'hermite_block_inputs':8,'hermite_vector_groups':2,'hermite_vector_polynomial_lanes':4},'events4':{'sparse_event_push':4,'sparse_nonzero_events':3,'sparse_event_macs':8}}
 def mismatch(d,expect):return {k:[d[k],expect.get(k,0)]for k in names if d[k]!=expect.get(k,0)}
 for item in data:
  c=dict(zip(names,item['counts']));item['named_counts']=c
  if 'control'in item:
   errors=mismatch(c,expected[item['control']]);checks.append({'name':name+'/'+item['control'],'exact_expected':not errors,'errors':errors})
   if item['control']=='fir_four':
    missing=dict(c);missing['fir_inputs']=0;over=dict(c);over['fir_inputs']+=1
    negative += [{'candidate':name,'control':'disabled_input_counter','detected':bool(mismatch(missing,expected['fir_four']))},{'candidate':name,'control':'off_by_one_input_counter','detected':bool(mismatch(over,expected['fir_four']))}]
  else:
   errs=[]
   if c['history_frame_writes']!=item['n']:errs.append('history writes')
   if c['detector_frames']!=(item['n']if item['cap']else 0):errs.append('detector frames')
   # FIR input count includes each interpolation phase, direct decimator and G/fused block.
   sparse_frames=c['sparse_base_mirror_writes']//2
   if c['fir_inputs']!=c['up_high_samples']+c['down_high_samples']+c['fused_base_samples']+sparse_frames:errs.append('physical FIR input closure')
   if c['sparse_hi_mirror_writes']!=2*c['sparse_event_push']:errs.append('sparse high history/event closure')
   if c['replay_base_frames']!=item['selected'][5]:errs.append('replay mismatch')
   if c['fade_frames']>item['n']:errs.append('fade overflow')
   checks.append({'name':name+'/'+item['event'],'invariants_pass':not errs,'errors':errs})
 (A/(name+'-named.json')).write_text(json.dumps(data,indent=2)+'\n')
failures += [c for c in checks if any(c.get(k)is False for k in ['audio_exact','input_exact','exact_expected','invariants_pass'])]+[n for n in negative if not n['detected']]
for f in [Path(__file__),A/'runtime_operation_counters.hpp',A/'instrumentation.patch',*[Path(x)for x in base if str(x).endswith('.o')]]:hashes[str(f)]=sha256(f)
write_json(A/'result.json',dict(worker_id='092',question='Physical work counters on current contiguous and BALANCED contiguous paths',kind='deterministic_counter_validation',status='complete_with_retained_failures' if failures else 'complete',method={'rate':48000,'callback':1,'schedules':'065 event schedule reused as control on two NEW candidate trees; asymmetric nonmusical numerical signal','counter_names':names,'contracts':'See README and private staged header; source increments only, no clocks or audio feedback.'},commands=commands,hashes=hashes,scalar_metrics=rows,checks=checks,negative_controls=negative,full_failures=failures,conclusion='Physical counter invariants and independent small controls checked; selected-factor work is not physical work. See retained failures and named counters.',limitations=['Limiter island bypasses compressor and SDK dispatch.','FIR counters observe validated wrapper executions; nominal MAC and internal history bytes are source-model counts, not CMSIS instruction observations.','One-frame schedule does not exercise BALANCED multi-frame permit/rebuild path; no complete detector operation count or exhaustive reset/copy bytes.','No timing, quality promotion, hardware or production claim.'],artifacts={'runnable':str(A/'run.py'),'private':str(W)}))
print(json.dumps({'checks':len(checks),'negative_controls':negative,'failures':failures}))
