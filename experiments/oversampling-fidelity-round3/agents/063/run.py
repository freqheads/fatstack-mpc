from pathlib import Path
import json, shutil, subprocess, hashlib
import numpy as np
from dsp_lab.provenance import sha256,write_json
A=Path(__file__).resolve().parent;R=A.parents[3];O=Path('/private/tmp/fatstack-r3-063');commands=[];rows=[];failures=[]
harness=r'''
#include "src/Fatstack.cpp"
#include <fstream>
#include <iostream>
int main(int argc,char**argv){std::ofstream out(argv[1],std::ios::binary);std::ofstream inputs(std::string(argv[1])+".input",std::ios::binary);
for(int factor:{2,3})for(int witness=0;witness<5;++witness){
 hotShared=0;FatstackLimiterIsland p;p.prepare(1,48000);p.reset(factor);bool fired=false;int event=-1,before=0,after=0,routeBefore=0,routeAfter=0;unsigned long long shareAt=0,hotAt=0,monoWords=0;int downFades=0,upSafety=0;
 for(int n=0;n<19000;++n){
  double l=(n<4096?1.7:.0001)*std::sin(n*.143)+ (n<4096?.3:.00002)*std::cos(n*.317),r=l;
  if(n>18200)l=r=0;
  if(!fired && ((witness==4&&n==3901)||(witness!=4&&p.remaining>0&&p.remaining<300))){fired=true;event=n;before=p.remaining;routeBefore=p.mode;shareAt=p.monoSharedFrames();hotAt=hotShared;}
  if(fired&&n>=event&&n<event+39){if(witness==1)r+=1.7;else if(witness==2){l=0.;r=-0.;}else r+=.00017;}
  if(n<event||!fired){float lf=l,rf=r;if(std::memcmp(&lf,&rf,4)==0)++monoWords;}
  float k=.94f,legacy=0;double gain=1;int oldRemaining=p.remaining;auto oldSafety=p.safetyUpshifts;
  inputs.write(reinterpret_cast<char*>(&l),8);inputs.write(reinterpret_cast<char*>(&r),8);inputs.write(reinterpret_cast<char*>(&k),4);inputs.write(reinterpret_cast<char*>(&gain),8);p.begin(factor);FatstackLimiterIsland::observe(&p,&l,&r,&k,&legacy,&legacy,&gain,true,false,1);
  if(!oldRemaining&&p.remaining)++downFades;if(p.safetyUpshifts>oldSafety)++upSafety;
  if(n==event){after=p.remaining;routeAfter=p.mode;}
  for(int c=0;c<2;++c)out.write(reinterpret_cast<char*>(&p.output[c][0]),4);
  if(witness==3&&n==18000){p.reset(factor);}
 }
 std::cout<<"{\"factor\":"<<(1<<factor)<<",\"witness\":"<<witness<<",\"event\":"<<event<<",\"remaining_before\":"<<before<<",\"remaining_after\":"<<after<<",\"route_before\":"<<routeBefore<<",\"route_after\":"<<routeAfter<<",\"shared_before\":"<<shareAt<<",\"hot_shared_before\":"<<hotAt<<",\"exact_mono_frames_before\":"<<monoWords<<",\"down_fades\":"<<downFades<<",\"safety_upshifts\":"<<upSafety<<"}\n";
}
}
'''
for name in ['balanced','050']:
 B=Path('/private/tmp/fatstack-r3-'+name);report=R/('experiments/oversampling-fidelity-round3/coordinator/results/balanced.json' if name=='balanced' else 'experiments/oversampling-fidelity-round3/agents/050/result.json');bc=next(c for c in json.load(open(report))['commands'] if '-dynamiclib' in c)
 base=(B/'src/LimiterIsland.h').read_text()
 start=base.index('                    bool copied=');end=base.index(';',start)+1;copy=base[start:end]
 for label in ['independent','eager','deferred','negative']:
  S=O/name/label;shutil.copytree(B/'src',S/'src',dirs_exist_ok=True)
  s=base.replace('class FatstackLimiterIsland {','inline unsigned long long hotShared=0;\nclass FatstackLimiterIsland {\npublic:')
  if label=='independent':s=s.replace('if(equalSinceReset)for','equalSinceReset=false; if(equalSinceReset)for')
  if label=='negative':s=s.replace(copy,'                    bool copied=true;')
  if label=='deferred':
   s=s.replace('std::uint64_t sharedFrames=0;','std::uint64_t sharedFrames=0;bool rightDeferred=false;').replace('equalSinceReset=true;sharedFrames=0;','equalSinceReset=true;sharedFrames=0;rightDeferred=false;')
   s=s.replace('            for(int c=0;c<2;++c){\n                if(c==1 && equalSinceReset)', '            if(!equalSinceReset&&rightDeferred){'+copy+'if(!copied)std::abort();rightDeferred=false;}\n            for(int c=0;c<2;++c){\n                if(c==1 && equalSinceReset)')
   s=s.replace(copy+'\n                    if(copied)', '                    bool copied=true;rightDeferred=true;\n                    if(copied)')
  s=s.replace('if(copied){sharedFrames+=count;', 'if(copied){'+('if(!linearOnly)' if name=='050' else '')+'hotShared+=count;sharedFrames+=count;')
  (S/'src/LimiterIsland.h').write_text(s);(S/'harness.cpp').write_text(harness)
  cmd=[v.replace(str(B/'src/Fatstack.cpp'),str(S/'harness.cpp')) for v in bc if v not in ['-shared','-dynamiclib']];cmd+=['-DFATSTACK_LIMITER_ISLAND','-DFATSTACK_ISLAND_AUTO'];cmd[cmd.index('-o')+1]=str(S/'probe');commands.append(cmd)
  q=subprocess.run(cmd,capture_output=True,text=True);assert q.returncode==0,q.stderr
  run=[str(S/'probe'),str(S/'output.f32')];commands.append(run);q=subprocess.run(run,capture_output=True,text=True);assert q.returncode==0,q.stderr
  evidence=[json.loads(line) for line in q.stdout.splitlines()];(S/'trace.json').write_text(json.dumps(evidence,indent=2))
  if label!='independent':
   a=np.fromfile(O/name/'independent/output.f32',dtype='<u4').reshape(10,19000,2);b=np.fromfile(S/'output.f32',dtype='<u4').reshape(a.shape)
   for i,e in enumerate(evidence):
    unequal=int(np.count_nonzero(a[i]!=b[i]));delta=np.abs(a[i].view('<f4').astype(float)-b[i].view('<f4').astype(float));row=dict(topology=name,variant=label,unequal_words=unequal,max_abs=float(np.max(delta)),**e);rows.append(row)
    if label!='negative' and unequal:failures.append(row)
    if label!='negative' and (e['event']<0 or e['hot_shared_before']==0):failures.append(dict(gate='coverage',**row))
write_json(A/'result.json',dict(worker_id='063',question='Stereo divergence after long verified true mono history in observer handovers',kind='actual_native_sdk_translation_observer_state_probe',status='failed' if failures else 'bounded_pass',method='Actual compiled Fatstack.cpp and production Path/CMSIS kernels. Call actual static observe entry point one frame at a time. Each run starts4096 hot exactly identical channel frames, then quiet hold/downfade; diverge after fade has <300 remaining. Witness1 hot divergence triggers actual safety upward handover; witness2 uses signedzero; witness3 reset during tails; witness4 hot FIR divergence before quiet. Compare eager/deferred sharing to same-topology independent stereo. Deliberate omitted state-copy negative retained. No fitting/trimming.',commands=commands,hashes={str(p):sha256(p) for p in [Path(__file__),*[p for p in O.glob('*/*/src/*') if p.is_file()],*[Path(v) for c in commands for v in c if v.endswith('.o')],*O.glob('*/*/harness.cpp'),*O.glob('*/*/probe'),*O.glob('*/*/output.f32'),*O.glob('*/*/output.f32.input'),*O.glob('*/*/trace.json'),*Path('/private/tmp/fatstack-r3-050/dsp-lab/src/dsp_lab/include/dsp_lab').glob('*.hpp'),*Path('/private/tmp/fatstack-r3-balanced/dsp-lab/src/dsp_lab/include/dsp_lab').glob('*.hpp')]},scalar_metrics=dict(cases=len(rows),candidate_failures=len(failures),negative_mismatch_cases=sum(r['variant']=='negative' and r['unequal_words']>0 for r in rows)),cases=rows,full_failures=failures,conclusion='See retained exact-word results and explicit hot-sharing/fade evidence. No speed, quality-over1x, hearing or hardware claim.',limitations=['Native macOS only; no timing, MPC execution, listening or hardware.','Actual observer entry point and compiled SDK translation are exercised; not full upstream compressor automation or SDK host ABI.','One-frame observer spans isolate state continuity; callback partition coverage is outside this probe.','Upward safety route cancels fade by design; no upward smooth fade is claimed.','050 frozen scope remains intentionally nonexact versus earlier parents; each sharing variant is compared only to050 independent stereo.','No new generic shared kernel; existing copySignalStateFrom API used unchanged.'],artifact=str(A/'run.py')))
print(json.dumps(dict(cases=len(rows),failures=len(failures),negative_mismatch_cases=sum(r['variant']=='negative' and r['unequal_words']>0 for r in rows))))
