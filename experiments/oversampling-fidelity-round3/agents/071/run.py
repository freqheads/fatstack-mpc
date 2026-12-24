from pathlib import Path
import json,sys,shutil,subprocess,difflib,hashlib
from types import SimpleNamespace
import numpy as np
from scipy.signal import firwin,resample_poly
from dsp_lab import signals
from dsp_lab.provenance import sha256,write_json,toolchain
A=Path(__file__).resolve().parent;R=A.parents[3];P=Path('/private/tmp/fatstack-r3-071');P.mkdir(exist_ok=True)
sys.path.insert(0,str(R/'experiments/adaptive-oversampling'));import run_study as study
src=R/'mpc-skin/plugins/Fatstack/src';shutil.copytree(src,P/'src',dirs_exist_ok=True)
p=P/'src/Fatstack.cpp';old=p.read_text();assert old.count('std::clamp(rate, 8000.0, 384000.0)')==2
new=old.replace('std::clamp(rate, 8000.0, 384000.0)','std::max(rate, 8000.0)');p.write_text(new)
(A/'reference.patch').write_text(''.join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),fromfile='a/private-reference/Fatstack.cpp',tofile='b/private-reference/Fatstack.cpp')))
build=json.loads(Path('/private/tmp/fatstack-stable-island-final/build.json').read_text());cmd=build['variants']['auto']['command'][:];cmd=[str(p) if s==str(src/'Fatstack.cpp') else s for s in cmd];cmd[cmd.index('-o')+1]=str(P/'reference.dylib');subprocess.run(cmd,check=True,capture_output=True)
# Compile direct probes of the exact production coefficient functions, without changing them.
cpp=P/'clocks.cpp';cpp.write_text('''#include "HighpassControl.h"
#include "DynamicsMath.h"
#include <cstdio>
int main(){for(double r:{384000.,768000.,1536000.}){double smooth=1-std::exp(-1/(.015*r));float d=fatstackHighpass::controlDecay(r);double e=0;for(int n=0;n<int(.001*r);++n)e=fatstackDynamics::envelope(e,1.f);printf("%.0f %.17g %.17g %.17g %.17g %.17g\\n",r,smooth,double(d),std::pow(double(d),r*.01),e,-1/(r*std::log(fatstackDynamics::decay(true))));}}''')
c=['clang++',*build['flags'],'-I'+str(P/'src'),str(cpp),'-o',str(P/'clocks')];subprocess.run(c,check=True,capture_output=True)
clocktext=subprocess.check_output([str(P/'clocks')],text=True);(A/'clocks.txt').write_text(clocktext)
args=SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=P/'reference.dylib');commands=[cmd,c,[str(P/'clocks')]]
def render(x,rate,block):
 commands.append(study.command(args,'render',rate,block,[90,70,6],'1x',False,len(x)))
 return study.render(args,x,rate,block,[90,70,6],'1x')[0]
t=signals.time_axis(48000,8192);z=(signals.tone(t,997,.5)+signals.tone(t,10501,.24))*((t>.025)&(t<.11));z[2048:2052]+=.7;x=signals.stereo(z,-.61*z).astype(np.float32)
raw={'input':x};rows=[];aligned={}
for f in [8,16,32]:
 taps=firwin(128*f+1,.98/f,window='blackman');hi=resample_poly(x,f,1,axis=0,window=taps).astype(np.float32);y=render(hi,48000*f,128*f);raw['high_'+str(f)]=y
 raw['raw_'+str(f)]=resample_poly(y,1,f,axis=0,window=taps).astype(np.float32)
 aligned[f]=resample_poly(np.pad(y,((32*f-32,32),(0,0))),1,f,axis=0,window=taps).astype(np.float32);raw['analytical_'+str(f)]=aligned[f]
 if f>8:rows.append({'from':f//2,'to':f,'raw':study.score(raw['raw_'+str(f)],raw['raw_'+str(f//2)],48000),'analytical32base':study.score(aligned[f],aligned[f//2],48000)})
 if f==16:
  neg=render(hi,48000*f,37);raw['negative_callback37']=neg;negative=study.score(y,neg,48000*f)
same=np.repeat(x[:2048],4,axis=0);a=render(same,768000,128);b=render(same,1536000,128);raw.update(clock_input=same,clock768=a,clock1536=b);clock=study.score(a,b,768000)
np.savez(P/'records.npz',**raw)
result={'worker_id':'071','question':'Does removing only the private wrapper rate clamp qualify a full-chain elapsed-time reference?','kind':'changed_private_policy_actual_falsification','status':'completed_reference_rejected','method':{'changed_policy':'ONLY two private wrapper 384k clamps changed to lower-bound-only max. Generated core 3.072MHz cap unchanged; all requested rates below it. Production untouched.','resampling':'Same005 Blackman128base support .98/f firwin and scipy centered resample_poly. Raw retained; analytical32base padding is declared, no fitted delay/gain/trim.','controls':'Fatness90 Color70 Gain6; stereo startup, impulse, gated tones, silence/tail; held controls.','negative_cadence':'768k callbacks2048 versus37 high frames.','clock_probe':'Actual compiled HighpassControl and DynamicsMath functions, envelope step at1ms elapsed; no replacement mathematical model.'},'commands':commands,'hashes':{'script':sha256(A/'run.py'),'patch':sha256(A/'reference.patch'),'reference_library':sha256(P/'reference.dylib'),'host':sha256(args.output/'host'),'records':sha256(P/'records.npz'),'input':hashlib.sha256(x.tobytes()).hexdigest(),'source_files':{str(f.relative_to(P)):sha256(f) for f in (P/'src').glob('*') if f.is_file()},'production_wrapper':sha256(src/'Fatstack.cpp'),'005_result':sha256(R/'experiments/oversampling-fidelity-round3/agents/005/result.json')},'build_flags':build['flags'],'cmsis_objects':build['cmsis_objects'],'shared_dependency':toolchain(),'scalar_metrics':{'convergence_cases':len(rows),'convergence_passes':sum(v['analytical32base']['screen_pass'] for v in rows),'same_sequence_rate_unequal_words':clock['unequal_float_words'],'negative_cadence_unequal_words':negative['unequal_float_words']},'convergence':rows,'same_sequence_clock':clock,'negative_cadence':negative,'compiled_clock_rows_columns':['rate','output_smoothing_coefficient','hp_control_decay','hp_retention_after10ms','compressor_envelope_after1ms_step','compressor_attack_tau_seconds'],'compiled_clock_rows':[[float(z) for z in s.split()] for s in clocktext.splitlines()],'full_failures':[v for v in rows if not v['analytical32base']['screen_pass']],'conclusion':'Private clamp removal restores distinct nominal-rate behavior but does not qualify an elapsed-time full-chain oracle. Compressor envelope decay is fixed to44100sample clock in DynamicsMath, so physical attack/release shrink as reference rate rises. HP fastapprox Float clock also drifts; Color32frame ramps and64frame chunk cadence remain. No converged reference claimed.','limitations':['No CPU clocks, quality-over1x, speed, device or listening claim.','Same production math and rate-dependent Float filters are not independent oracle.','Held controls only; dynamic clock functions tested directly, not automated full control cohort.','No new reusable mechanism created; private change is plugin-specific reference policy.','005 identical-discrete-input exactclamp witness retained untouched; no unchanged aboveclamp retry.','Original numerical gates retained; no promoted passband/phase/alias acceptance domain.'],'artifact_paths':[str(A/'run.py'),str(A/'reference.patch'),str(A/'clocks.txt'),str(P/'records.npz')]}
write_json(A/'result.json',result);print(json.dumps(result['scalar_metrics']));print(clocktext)
