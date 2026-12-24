from pathlib import Path
import subprocess,json,hashlib,shutil,math
ROOT=Path(__file__).resolve().parents[4]
OUT=Path(__file__).resolve().parent
TMP=Path('/private/tmp/fatstack-r3-070');TMP.mkdir(exist_ok=True)
SRC=Path('/private/tmp/fatstack-r3-071/src')
INC=Path('/private/tmp/fatstack-1.3-release-venv/lib/python3.13/site-packages/dsp_lab/include')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
cpp=r'''
#include "DynamicsMath.h"
#include "HighpassControl.h"
#include <dsp_lab/runtime_smoothing.hpp>
#include <cstdio>
#include <cstring>
#include <cstdint>
using dsp_lab::runtime::SmoothingForm;
// Plugin-specific reference policy: actual native retention, explicit rate ratio.
// At unity call the original function; never infer nominal seconds as coefficient.
double env(double state,float input,double ratio){
 if(ratio==1.)return fatstackDynamics::envelope(state,input);
 double target=fatstackDynamics::finiteSample(input);
 double d=std::pow(fatstackDynamics::decay(target>state),1./ratio);
 return dsp_lab::runtime::smooth<double,SmoothingForm::fusedDecay>(state,target,d);
}
float hpNative(float state,float target,float d){return std::fma(d,state-target,target);}
double hpReference(double state,float target,float native,double ratio){
 if(ratio==1.)return hpNative(float(state),target,native);
 return dsp_lab::runtime::smooth<double,SmoothingForm::fusedDecay>(state,target,std::pow(double(native),1./ratio));
}
int main(){
 for(double base:{44100.,48000.,96000.}) for(int ratio:{1,2,4,8,16,32}){
  double worst=0,baseExact=0;
  double a=0,b=0;
  // Mixed step/silence/recovery at identical physical base-frame boundaries.
  for(int n=0;n<12000;++n){float input=n<2500?1.f:n<8000?0.f:.25f;
   a=fatstackDynamics::envelope(a,input);
   for(int k=0;k<ratio;++k)b=env(b,input,ratio);
   worst=std::max(worst,std::abs(a-b));
   if(ratio==1 && std::memcmp(&a,&b,sizeof a))baseExact++;
  }
  float native=fatstackHighpass::controlDecay(base);double h=0;float hn=0,hf=0;
  float highFloat=float(std::pow(double(native),1./ratio));double wh=0,wf=0;
  for(int n=0;n<12000;++n){float t=n<4000?1.f:0.f;hn=hpNative(hn,t,native);
   for(int k=0;k<ratio;++k){h=hpReference(h,t,native,ratio);hf=hpNative(hf,t,highFloat);}
   wh=std::max(wh,std::abs(double(hn)-h));wf=std::max(wf,std::abs(double(hn)-hf));
  }
  // Use actual rounded native decay, not nominal .00269/.0329 times.
  double tauA=-1./(base*std::log(fatstackDynamics::decay(true)));
  double tauR=-1./(base*std::log(fatstackDynamics::decay(false)));
  double tauH=-1./(base*std::log(double(native)));
  double attack=0,release=1,hp=0;int ticks=int(std::llround(.01*base))*ratio;
  for(int n=0;n<ticks;++n){attack=env(attack,1.f,ratio);release=env(release,0.f,ratio);hp=hpReference(hp,1.f,native,ratio);}
  // Shared integer elapsed helper remains available for native sleeping cadence.
  double elapsed=dsp_lab::runtime::elapsedDecay(double(native),uint64_t(64));
  printf("%.0f %d %.17g %.17g %.17g %.17g %.17g %.17g %.17g %.17g %.17g %.17g %.17g\n",base,ratio,worst,baseExact,wh,wf,tauA,tauR,tauH,attack,release,hp,elapsed);
 }
}
'''
(TMP/'probe.cpp').write_text(cpp)
flags=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-fno-omit-frame-pointer','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(INC),'-I'+str(SRC),str(TMP/'probe.cpp'),'-o',str(TMP/'probe')]
subprocess.run(flags,check=True)
raw=subprocess.check_output([str(TMP/'probe')],text=True);(OUT/'clocks.txt').write_text(raw)
keys=['base_rate','ratio','compressor_max_error','base_unequal_steps','control_double_max_error','control_float_max_error','attack_tau_seconds','release_tau_seconds','hp_tau_seconds','attack_at_10ms','release_at_10ms','hp_at_10ms','native_64frame_elapsed_retention']
rows=[dict(zip(keys,map(float,line.split()))) for line in raw.splitlines()]
shutil.copyfile(TMP/'probe.cpp',OUT/'probe.cpp')
fail=[]
for r in rows:
 if r['compressor_max_error']>1e-10:fail.append({'gate':'compressor boundary error <=1e-10','row':r})
 if r['base_unequal_steps']:fail.append({'gate':'native compressor word exact','row':r})
 # Declared stage-only numerical screen, not audio or acceptance threshold.
 if r['control_double_max_error']>1e-5:fail.append({'gate':'control native-boundary error <=1e-5','row':r})
negative=[r for r in rows if r['control_float_max_error']>1e-5]
result={'worker_id':'070','question':'Does elapsed retiming from actual native compressor and control coefficients preserve physical stage timing?','kind':'reference_only_actual_compiled_stage','status':'completed_stage_only_fullchain_unqualified','method':{'anchor':'Actual production DynamicsMath::decay and HighpassControl::controlDecay at each native 44100/48000/96000 rate. ratio1 dispatches original envelope/control arithmetic exactly. Higher-rate retention=pow(actual_native_retention,1/ratio), double state; explicit intentional reference precision policy.','shared_api':'Installed runtime_smoothing.hpp smooth<double,fusedDecay> and elapsedDecay; no generic mechanism introduced.','input':'12000 native frames: compressor unit2500 / zero5500 / quarter4000, control unit4000 / zero8000. Each original frame held ratio times; compare every native boundary; no fitting, normalization, delay, trimming.','cadence':'Control advances once per high-rate active frame. Native64-frame sleeping retention recorded using shared elapsedDecay. Actual core also has callback-relative64-frame dirty/absorb boundaries,32-active-frame filter ramps and bias cadence; those remain unqualified and are not silently retimed here.','declared_stage_screens':{'compressor_max_abs_error':1e-10,'control_max_abs_error':1e-5,'native_compressor_word_mismatches':0}},'commands':[flags,[str(TMP/'probe')]],'hashes':{'script':sha(__file__),'probe_source':sha(TMP/'probe.cpp'),'probe_binary':sha(TMP/'probe'),'DynamicsMath.h':sha(SRC/'DynamicsMath.h'),'HighpassControl.h':sha(SRC/'HighpassControl.h'),'cadence_source_FatstackCore.h':sha(SRC/'FatstackCore.h'),'FastApproxMath.h':sha(SRC/'FastApproxMath.h'),'shared_runtime_smoothing':sha(INC/'dsp_lab/runtime_smoothing.hpp'),'prior005_result':sha(ROOT/'experiments/oversampling-fidelity-round3/agents/005/result.json'),'prior071_result':sha(ROOT/'experiments/oversampling-fidelity-round3/agents/071/result.json'),'input_definition':hashlib.sha256(b'12000:env1x2500,0x5500,.25x4000;hp1x4000,0x8000;native frames;held ratio times').hexdigest()},'scalar_metrics':{'stage_cases':len(rows),'stage_failures':len(fail),'compressor_max_abs_error':max(r['compressor_max_error'] for r in rows),'control_double_max_abs_error':max(r['control_double_max_error'] for r in rows),'control_float_max_abs_error':max(r['control_float_max_error'] for r in rows),'native_compressor_word_mismatches':sum(r['base_unequal_steps'] for r in rows),'float_precision_negative_cases':len(negative)},'shared_dependency':{'package':'freqheads-dsp-lab','version':'1.2.0.dev6','source_commit':'a88aeb1fca6d05d12e6ce8818a9e3cb279d9127a','provenance':'Installed headers; metadata carried from unchanged071 dependency evidence; header hash independently retained.'},'records':rows,'failures':fail,'negative_float_precision_failures':negative,'conclusion':'Elapsed retiming anchored to actual native coefficients fixes isolated physical compressor/control timing within declared stage screens, with exact native compressor branch. A higher-rate Float control path fails the declared1e-5 screen in retained cases; double reference precision is intentional. This does not qualify a full-chain oracle.005 clamp and071 uncapped-only failures remain unchanged.','limitations':['No full plugin build/render or full-chain convergence/passband/phase/alias validation.','Production/native coefficients remain intentionally rate-specific; native96k compressor tau differs from44.1k. No claim of nominal attack timing.','High-rate double control does not reproduce native Float accumulation/stagnation; its bounded deviation is retained.','Native HP initialization32-frame coefficient ramp, Color32frame refresh/ramp, filter bias, callback-relative64-frame absorb/sleep and wrapper clocks still require explicit prospective policies.','No CPU timing, speed, quality-over1x, hearing, hardware, deployment or production claim.','No production/pin/shared checkout changed. No staged reusable code introduced; plugin-specific policy uses installed shared APIs.'],'artifact_paths':[str(OUT/'probe.cpp'),str(OUT/'clocks.txt'),str(TMP/'probe')],'run_command':'/private/tmp/fatstack-1.3-release-venv/bin/python '+str(Path(__file__).resolve())}
(OUT/'result.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result['scalar_metrics'],indent=2))
