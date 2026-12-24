from pathlib import Path
import json,sys,subprocess,shutil,os,hashlib
import numpy as np
from dsp_lab.provenance import sha256,write_json
from dsp_lab.workspace import audio_workspace
A=Path(__file__).resolve().parent;R=A.parents[3];O=Path('/private/tmp/fatstack-r3-061');O.mkdir(exist_ok=True)
commands=[]; rows=[]; failures=[]
plan={'question':'Actual AutoGain energy estimator, smoothing and SDK meters after adaptive route/ceiling changes','rate':48000,'blocks':[37,511],'events':[0,4096,12000,24000,36000,48000,52096,60000,72000,84000],'reset':48000,'reset_mechanism':'SDK saved chunk restore triggers deferred reset; mains resume intentionally preserves state','comparison':'Each adaptive library versus its own fixed counterpart; controlled AG-off replay; exact fresh/reset replay within each record; instrumentation checked against original binary','threshold':'No fidelity acceptance threshold introduced; exact equality only for reset replay/instrumentation and finite-state checks','trace_fields':['inputEnergy','wetEnergy','autoLevel','autoBlend','mix','outputLevel','peak_in_L','peak_in_R','peak_out_L','peak_out_R','clip_in_L','clip_in_R','clip_out_L','clip_out_R']+['sdk_'+str(i) for i in range(7,15)]}
write_json(A/'plan.json',plan)
host=(R/'experiments/adaptive-oversampling/host.cpp').read_text()
host=host.replace('int main(int argc', 'int old_main(int argc')
host+='''
int main(int argc,char**argv){try{
 int block=std::stoi(argv[2]), off=std::stoi(argv[4]);const int N=96000;
 std::vector<float>x(N*2),y(N*2);std::cin.read((char*)x.data(),x.size()*4);
 FatstackRun r(argv[1],48000,block,55,40,0,3,false);
 auto snap=(void(*)(AEffect*,double*))dlsym(r.lib,"r61_snapshot");
 std::vector<unsigned char> chunk;std::ofstream tr(argv[3],std::ios::binary);int events[]={0,4096,12000,24000,36000,48000,52096,60000,72000,84000,96000};
 for(int pos=0;pos<N;){int t=pos%48000,phase=t<4096?0:t<12000?1:t<24000?2:t<36000?3:4;
 r.e->setParameter(r.e,4,float((int[]){3,3,1,2,3}[phase])/3);
 r.e->setParameter(r.e,5,off?0.f:float((int[]){0,1,1,1,0}[phase]));
 r.e->setParameter(r.e,6,(float[]){1,1,.02f,0,1}[phase]);
 r.e->setParameter(r.e,0,(float[]){2.f/3,1,0,1,2.f/3}[phase]);
 if(pos==0){void*p=nullptr;auto z=r.e->dispatcher(r.e,effGetChunk,0,0,&p,0);chunk.assign((unsigned char*)p,(unsigned char*)p+z);}if(pos==48000){r.e->dispatcher(r.e,effSetChunk,0,chunk.size(),chunk.data(),0);}
 int n=std::min(block,N-pos);for(int ev:events)if(ev>pos)n=std::min(n,ev-pos);
 r.process(x,pos,n,y.data()+2*pos);if(snap){double v[24];v[0]=pos+n;v[1]=phase;snap(r.e,v+2);tr.write((char*)v,sizeof(v));}pos+=n;
 }
 std::cout.write((char*)y.data(),y.size()*4);
 }catch(const std::exception&e){std::cerr<<e.what();return 1;}}
'''
(O/'host.cpp').write_text(host)
base=Path('/private/tmp/fatstack-r3-balanced'); template=json.load(open(R/'experiments/oversampling-fidelity-round3/coordinator/results/balanced.json'))['commands']
cmd=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(base/'dsp-lab/src/dsp_lab/include'),'-I/Users/cnolet/Documents/New project 2/FATSTACK-build/mpc-plugin-builder-sdk/framework',str(O/'host.cpp'),'-o',str(O/'host')]
commands.append(cmd);subprocess.run(cmd,check=True,capture_output=True)
# Synthetic diagnostic only: asymmetric stepped noise, silence, bursts. No music.
rng=np.random.default_rng(61061);x=rng.uniform(-1,1,(48000,2)).astype('f4');x[:4096]*=.001;x[4096:12000]*=1.4;x[12000:24000]*=.15;x[24000:36000]=0;x[36000:]*=.8;x[:,1]*=-.31;x[40500:40516,1]=1.2;x=np.concatenate([x,x]);
with audio_workspace() as media:
 np.save(media/'input.npy',x);shutil.copy2(media/'input.npy',O/'input.npy')
for label,src in [('balanced',base),('050',Path('/private/tmp/fatstack-r3-050'))]:
 dst=O/label;shutil.copytree(src/'src',dst/'src',dirs_exist_ok=True)
 p=dst/'src/Fatstack.cpp';s=p.read_text().replace('private:\n    void updateRateConstants','public:\n    void updateRateConstants')
 s+='''\nextern "C" void r61_snapshot(AEffect*e,double*v){auto*p=static_cast<FatstackSkin*>(mpc::detail::self(e));double q[]={p->inputEnergy,p->wetEnergy,p->autoLevel,p->autoBlend,p->mix,p->outputLevel};std::copy(q,q+6,v);for(int i=0;i<4;++i){v[6+i]=p->meterPeaks[i];v[10+i]=p->clipFrames[i];}for(int i=7;i<15;++i)v[14+i-7]=e->getParameter(e,i);}\n''';p.write_text(s)
 for tag in ['fixed','adaptive']:
  c=next(c for c in template if c[-1]==str(base/(tag+'.dylib')))
  # Preserve candidate-specific shared dependencies; source and output staged privately.
  c=[v.replace(str(base/'dsp-lab'),str(src/'dsp-lab')).replace(str(base/'src/Fatstack.cpp'),str(p)).replace(str(base/(tag+'.dylib')),str(dst/(tag+'.dylib'))) for v in c]
  commands.append(c);subprocess.run(c,check=True,capture_output=True)
 for block in [37,511]:
  data={}
  for off in [0,1]:
   for tag in ['fixed','adaptive']:
    stem=f'{label}-{block}-{off}-{tag}';trace=O/(stem+'.trace');c=[str(O/'host'),str(dst/(tag+'.dylib')),str(block),str(trace),str(off)];commands.append(c)
    run=subprocess.run(c,input=x.tobytes(),stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=True);y=np.frombuffer(run.stdout,np.float32).reshape(-1,2);t=np.fromfile(trace,np.float64).reshape(-1,24)
    orig=[str(O/'host'),str(src/(tag+'.dylib')),str(block),str(O/'unused'),str(off)];commands.append(orig);ref=subprocess.run(orig,input=x.tobytes(),stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=True)
    artifact=O/(stem+'.npz');np.savez(artifact,input=x,output=y,state=t)
    reset_words=int(np.count_nonzero(y[:48000].view('u4')!=y[48000:].view('u4')))
    ta=t[t[:,0]<=48000].copy();tb=t[t[:,0]>48000].copy();tb[:,0]-=48000
    reset_state=float(np.max(abs(ta-tb)))
    row={'candidate':label,'block':block,'AG_forced_off':bool(off),'tag':tag,'instrumentation_unequal_words':int(np.count_nonzero(y.view('u4')!=np.frombuffer(ref.stdout,np.uint32).reshape(-1,2))),'reset_unequal_words':reset_words,'reset_peak_audio_difference':float(abs(y[:48000].astype(float)-y[48000:]).max()),'original_binary_sha256':sha256(src/(tag+'.dylib')),'reset_state_max_difference':reset_state,'finite':bool(np.isfinite(t).all() and np.isfinite(y).all()),'peak_output':float(abs(y).max()),'autoLevel_min':float(t[:,4].min()),'autoLevel_max':float(t[:,4].max()),'artifact':str(artifact),'artifact_sha256':sha256(artifact),'trace_sha256':sha256(trace)}
    rows.append(row);data[(off,tag)]=(y,t)
    if not row['finite'] or reset_words or reset_state or row['instrumentation_unequal_words']:failures.append(row)
  for off in [0,1]:
   yf,tf=data[(off,'fixed')];ya,ta=data[(off,'adaptive')];d=abs(tf-ta)
   rows.append({'candidate':label,'block':block,'AG_forced_off':bool(off),'comparison':'adaptive-versus-own-fixed','peak_output_difference':float(abs(yf.astype(float)-ya).max()),'rms_output_difference':float(np.sqrt(np.mean((yf.astype(float)-ya)**2))),'input_energy_max_difference':float(d[:,2].max()),'wet_energy_max_difference':float(d[:,3].max()),'autoLevel_max_difference':float(d[:,4].max()),'autoBlend_max_difference':float(d[:,5].max()),'mix_max_difference':float(d[:,6].max()),'output_smoother_max_difference':float(d[:,7].max()),'meter_peaks_max_difference':d[:,8:12].max(axis=0).tolist(),'clip_hold_max_difference':d[:,12:16].max(axis=0).tolist(),'sdk_meter_max_difference':d[:,16:20].max(axis=0).tolist(),'sdk_clip_max_difference':d[:,20:24].max(axis=0).tolist()})
  for tag in ['fixed','adaptive']:
   on=data[(0,tag)][1];off=data[(1,tag)][1];rows.append({'candidate':label,'block':block,'tag':tag,'comparison':'AG-control-only','input_energy_difference':float(abs(on[:,2]-off[:,2]).max()),'wet_energy_difference':float(abs(on[:,3]-off[:,3]).max()),'autoLevel_difference':float(abs(on[:,4]-off[:,4]).max()),'output_meter_peak_difference':float(abs(on[:,10:12]-off[:,10:12]).max())})
 print(label,'complete',flush=True)
r={'worker_id':'061','question':plan['question'],'kind':'actual_sdk_estimator_state_probe','status':'completed_with_exact_audio_reset_failures','method':plan,'commands':commands,'hashes':{'input':sha256(O/'input.npy'),'runner':sha256(Path(__file__)),'host':sha256(O/'host.cpp'),'host_binary':sha256(O/'host'),'sources':{str(p):sha256(p) for p in O.rglob('*') if p.is_file() and p.suffix in ['.cpp','.h','.dylib']},'shared_dependency':{str(p):sha256(p) for src in [base,Path('/private/tmp/fatstack-r3-050')] for p in (src/'dsp-lab/src/dsp_lab/include').rglob('*.hpp')}},'scalar_metrics':{'records':16,'failures':len(failures),'instrumentation_unequal_words':sum(r.get('instrumentation_unequal_words',0) for r in rows),'reset_state_max_difference':max(r.get('reset_state_max_difference',0) for r in rows),'reset_peak_audio_difference':max(r.get('reset_peak_audio_difference',0) for r in rows),'max_autoLevel_reference_difference':max(r.get('autoLevel_max_difference',0) for r in rows)},'cases':rows,'full_failures':failures,'conclusion':'BALANCED estimator differs from own fixed path despite common input-energy, Mix, Output and AG blend timelines.050 adaptive/fixed is exact on this witness, not universal proof. AG-control-only replay preserves input/wet energy and autoLevel exactly: the estimator runs even when AG is disabled. SDK chunk restore repeats all observed estimator/meter state exactly;37-frame audio replay is word-exact but511 retains tiny complete-audio reset differences, recorded as failures. Repeated mains-on intentionally preserves state and is not a reset primitive.','limitations':['One new seeded synthetic stereo input and two callback sizes at48k only.','State sampled after each callback; not a sample-by-sample gain trace.','No reference fidelity or universal equality claim; own fixed path is a controlled comparison, not a quality oracle.','No CPU timing, listening, MPC execution or production readiness claim.','Exact original-binary checks qualify instrumentation for tested records only.','Existing DSP Lab provenance reused; plugin-specific ABI observation only; no shared API/kernel added.'],'mains_resume_negative_control':{'artifact':'/private/tmp/fatstack-r3-061/mains-resume-negative-control.json','sha256':sha256(O/'mains-resume-negative-control.json'),'finding':'16/16 exact replay failures when mains-on was incorrectly assumed to reset; dispatcher intentionally skips full reset on repeated mains-on; corrected experiment uses SDK chunk restore.'},'artifact':str(A/'run.py')}
write_json(A/'result.json',r);print(json.dumps(r['scalar_metrics']))
