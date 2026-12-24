from pathlib import Path
import json,hashlib,shutil,subprocess
import numpy as np
from dsp_lab.hosts import render_float32
A=Path(__file__).resolve().parent; R=A.parents[2]; S=Path('/private/tmp/fatstack-r4-091')
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(name,x):(A/name).write_text(json.dumps(x,indent=2)+'\n')
base=Path('/private/tmp/fatstack-r3-post-balanced');latest=Path('/private/tmp/fatstack-r4-transparency-holds')
for name,src,dsp in [('baseline',base/'src',base/'dsp-lab'),('latest',latest/'support/src',latest/'dsp-lab')]:
 shutil.copytree(src,S/name/'src',dirs_exist_ok=True);shutil.copytree(dsp,S/name/'dsp-lab',dirs_exist_ok=True)
shutil.copytree(S/'latest',S/'wrong',dirs_exist_ok=True)
p=S/'wrong/src/LimiterIsland.h';s=p.read_text();old='const double y=fatstackDynamics::multiply(x,fatstackMath::decibels(-.1f));';new='const double y=delayed.post?fatstackDynamics::multiply(x,fatstackMath::decibels(-.1f)):x;';assert s.count(old)==1;p.write_text(s.replace(old,new))
q=subprocess.run(['diff','-u','--label','a/src/LimiterIsland.h','--label','b/src/LimiterIsland.h',str(S/'latest/src/LimiterIsland.h'),str(p)],capture_output=True,text=True);(A/'wrong-flag-gating.patch').write_text(q.stdout)
x=np.zeros((2049,2),dtype=np.float32);x[256]=[.6,-.43];x[1024]=[-.51,.67];x[1600]=[.37,-.59]
objects=Path('/private/tmp/fatstack-r2-023/objects');obj=[objects/(n+'.o')for n in ['arm_fir_f32','arm_fir_init_f32','arm_fir_decimate_f32','arm_fir_decimate_init_f32']]
plan={'objective':'Actual corrected baseline/current root fixed FIR routing preserves unconditional minus0.1dB with inactive activity/post flags; wrong derivative must fail. Distinct from015/058: real island pipeline, history delay, FIR up/down and value(), no new cache.','inputs':{'frames':2049,'rate':48000,'stereo_impulses':{'256':[.6,-.43],'1024':[-.51,.67],'1600':[.37,-.59]},'input_sha256':hashlib.sha256(x.tobytes()).hexdigest(),'reset_before_frame':1536,'gain':'1 before777, .73123456789 before1301, then1.123456789','active':False,'post':[False,True]},'callbacks':[1,37,128,511],'factors':[2,4,8],'policies':['off','sdkdefault'],'sources':{str(p):h(p)for p in S.rglob('*')if p.is_file()},'external_objects':{str(p):h(p)for p in obj},'probe_sha256':h(A/'probe.cpp'),'runner_sha256':h(A/'run.py'),'no_fit':True,'limits':'Direct actual fixed-island integration, not wrapper/state/automatic route/CPU/hardware qualification.'};save('PLAN.json',plan)
result={'status':'running','plan_sha256':h(A/'PLAN.json'),'commands':[],'cases':[],'failures':[]}
cmsis=Path('/Users/cnolet/Documents/New project 2/fatstack-cmsis-study/CMSIS-DSP')
try:
 for policy,flags in [('off',['-ffp-contract=off','-fno-fast-math']),('sdkdefault',[])]:
  for variant in ['baseline','latest','wrong']:
   binary=S/(variant+'-'+policy)
   cmd=['clang++','-std=c++17','-O2','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1',*flags,'-I'+str(S/variant/'dsp-lab/src/dsp_lab/include'),'-I'+str(S/variant/'src'),'-I'+str(cmsis/'Include'),'-I'+str(cmsis/'PrivateInclude'),'-I'+str(cmsis/'ComputeLibrary/Include'),'-DARM_MATH_NEON','-DARM_MATH_LOOPUNROLL','-DDISABLEFLOAT16',str(A/'probe.cpp'),*map(str,obj),'-o',str(binary)]
   q=subprocess.run(cmd,capture_output=True,text=True);result['commands'].append({'argv':cmd,'exit':q.returncode,'stderr':q.stderr});save('result.json',result);assert q.returncode==0,q.stderr
   result['commands'][-1]['binary_sha256']=h(binary)
  for f in [1,2,3]:
   anchor=None
   for cb in [1,37,128,511]:
    ys={}
    for variant in ['baseline','latest','wrong']:
     for post in [0,1]:
      cmd=[str(S/(variant+'-'+policy)),str(cb),str(f),str(post)];ys[(variant,post)]=render_float32(cmd,x)
      result['commands'].append({'argv':cmd,'exit':0})
    ref=ys['baseline',0]
    if anchor is None:anchor=ref.copy()
    row={'policy':policy,'factor':2**f,'callback':cb,'frames':len(x),'input_sha256':plan['inputs']['input_sha256'],'output_hashes':{v+str(p):hashlib.sha256(y.tobytes()).hexdigest()for(v,p),y in ys.items()},'baseline_post_flag_mismatches':int(np.count_nonzero(ref.view(np.uint32)!=ys['baseline',1].view(np.uint32))),'latest_mismatches':int(np.count_nonzero(ref.view(np.uint32)!=ys['latest',0].view(np.uint32))),'latest_post_flag_mismatches':int(np.count_nonzero(ys['latest',0].view(np.uint32)!=ys['latest',1].view(np.uint32))),'partition_mismatches':int(np.count_nonzero(ref.view(np.uint32)!=anchor.view(np.uint32)))}
    diff=ys['wrong',0].astype(float)-ref.astype(float);idx=np.unravel_index(np.argmax(abs(diff)),diff.shape);row.update(wrong_mismatches=int(np.count_nonzero(ref.view(np.uint32)!=ys['wrong',0].view(np.uint32))),wrong_peak=float(np.max(abs(diff))),wrong_rms=float(np.sqrt(np.mean(diff**2))),witness={'frame':int(idx[0]),'channel':int(idx[1]),'correct':float(ref[idx]),'wrong':float(ys['wrong',0][idx])},wrong_trueflag_mismatches=int(np.count_nonzero(ref.view(np.uint32)!=ys['wrong',1].view(np.uint32))))
    result['cases'].append(row);save('result.json',result)
 result['status']='complete';result['summary']={'cases':len(result['cases']),'latest_mismatches':sum(r['latest_mismatches']for r in result['cases']),'post_flag_mismatches':sum(r['baseline_post_flag_mismatches']+r['latest_post_flag_mismatches']for r in result['cases']),'partition_mismatches':sum(r['partition_mismatches']for r in result['cases']),'wrong_mismatches':sum(r['wrong_mismatches']for r in result['cases']),'wrong_peak':max(r['wrong_peak']for r in result['cases'])}
except Exception as e:result['status']='failed';result['failures'].append(repr(e));raise
finally:save('result.json',result)
print(json.dumps(result.get('summary')))
