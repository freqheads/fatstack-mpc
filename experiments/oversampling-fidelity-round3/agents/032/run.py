from pathlib import Path
import sys,json,shutil,subprocess,hashlib
import numpy as np
from dsp_lab.provenance import sha256,write_json
from dsp_lab.workspace import audio_workspace
H=Path(__file__).resolve().parent;R=H.parents[3];O=Path('/private/tmp/fatstack-r3-032');B=Path('/private/tmp/fatstack-r3-planned/mono');N=18037
# Freeze fresh, plugin-specific numeric adversaries before compiling or invoking the probe.
t=np.arange(N);base=.00012*np.sin(t*.117); fixtures={}
for name in ['right_burst','left_history','antiphase','knee_drop','signed_zero','rejoin','near_knee','quiet']:
 l=base.copy();r=l.copy();k=np.full(N,.98,dtype='<f4')
 if name=='right_burst':r[13031:13049]=2.3
 if name=='left_history':l[12993:13022]=1.4;r[13023:13079]=.5
 if name=='antiphase':l[13031:13191]=1.8*np.sin(t[13031:13191]*1.27);r=-l
 if name=='knee_drop':l[13000:13100]=.96;r[13000:13100]=-.93;k[13033:13150]=.90
 if name=='signed_zero':l[12999:13080]=0.;r[12999:13080]=-0.;r[13111]=1.2
 if name=='rejoin':r[2901:2999]=-.8;l[13031:13051]=1.3;r[13031:13051]=1.3
 if name=='near_knee':l[13021:13183]=.92*np.cos(t[13021:13183]*2.8);r[13021:13183]=.96*np.sin(t[13021:13183]*.91);k[12900:13200]=np.linspace(.99,.90,300)
 l[16000:]=0;r[16000:]=0
 fixtures[name]=(l.astype('<f8'),r.astype('<f8'),k)
manifest={'frames':N,'rate':48000,'cases':{n:hashlib.sha256(b''.join(a.tobytes()for a in v)).hexdigest() for n,v in fixtures.items()},'expectation':'At every linear certificate, both actual channel interpolation magnitudes must remain below their delayed interpolated common knee. No fitted output adjustment. Left-only and mid-only detectors are retained negative controls. Fixed baseline resets only detector hold counter each frame; same kernel topology and production arithmetic. All startup and tails retained.'}
write_json(H/'frozen-inputs.json',manifest)
shutil.copytree(B/'src',O/'src',dirs_exist_ok=True)
p=O/'src/LimiterIsland.h';p.write_text(p.read_text().replace('class FatstackLimiterIsland {','class FatstackLimiterIsland {\npublic:'))
shutil.copyfile(H/'probe.cpp',O/'probe.cpp')
commands=json.load(open(R/'experiments/oversampling-fidelity-round3/coordinator/results/planned-composition.json'))['commands'];cmd=next(c for c in commands if str(B/'adaptive.dylib')in c)
cmd=[v.replace(str(B/'src/Fatstack.cpp'),str(O/'probe.cpp')).replace(str(B/'adaptive.dylib'),str(O/'probe')) for v in cmd if v not in ['-shared','-dynamiclib']]
# include resolves staged src adjacent to the probe; shared include stays immutable.
subprocess.run(cmd,check=True,capture_output=True);rows=[];failures=[];runs=[]
with audio_workspace() as ws:
 for name,vals in fixtures.items():
  inp=O/(name+'.bin');inp.write_bytes(b''.join(a.tobytes()for a in vals));op=ws/(name+'.f32');tr=O/(name+'.csv');run=[str(O/'probe'),str(inp),str(op),str(tr)];subprocess.run(run,check=True,capture_output=True);runs.append(run)
  shutil.copyfile(op,O/op.name)
  z=np.genfromtxt(tr,delimiter=',',names=True);y=np.fromfile(op,dtype='<f4').reshape(3,N,2,2)
  for ix,f in enumerate([2,4,8]):
   v=z[z['factor']==f];hot=np.maximum(v['left_abs'],v['right_abs'])>=1;false=np.where((v['linear']!=0)&hot)[0];neg={q:np.where((v[q]!=0)&hot)[0].tolist() for q in ['left_only','mid_only']}
   pk=[np.max(np.lib.stride_tricks.sliding_window_view(np.pad(np.abs(q),(80,0)),81),axis=1) for q in vals[:2]]
   km=np.min(np.lib.stride_tricks.sliding_window_view(np.pad(vals[2],(80,0),constant_values=np.inf),81),axis=1)
   expected=(np.maximum(pk[0],pk[1])*v['bound'])<np.minimum(1,km)*.98
   mismatches=np.where(expected!=(v['linear']!=0))[0].tolist()
   d=y[ix,:,0,:].astype(float)-y[ix,:,1,:];row=dict(case=name,factor=f,safe_frames=int(sum(v['linear'])),false_safe_frames=false.tolist(),negative_false_safe=neg,max_ratio_when_safe=float(np.max(np.maximum(v['left_abs'],v['right_abs'])[v['linear']!=0],initial=0)),auto_fixed_residual_peak=float(np.max(abs(d))),auto_fixed_residual_rms=float(np.sqrt(np.mean(d*d))),linear_route_frames=int(sum(v['route']>=4)),manual_channel_history_certificate_mismatch=mismatches,channel_independent_safe_counts=[int(sum(q*v['bound']<np.minimum(1,km)*.98))for q in pk],input_sha256=manifest['cases'][name],trace_sha256=sha256(tr),output_sha256=sha256(op));rows.append(row)
   if len(false) or mismatches:failures.append(row)
result=dict(worker_id='032',question='Does actual stereo-linked causal detector protect both channel FIR histories under asymmetry, antiphase and signed zero?',kind='actual_compiled_detector_and_FIR_falsification',status='bounded_certificate_pass' if not failures else 'false_safe_found',method=manifest['expectation'],commands=[cmd,*runs],hashes={str(p):sha256(p)for p in [H/'run.py',H/'probe.cpp',H/'frozen-inputs.json',O/'src/LimiterIsland.h',O/'probe',*[Path(c)for c in cmd if Path(c).is_file()],*O.glob('src/*'),*B.glob('dsp-lab/src/dsp_lab/include/dsp_lab/*.hpp')] if p.is_file()},scalar_metrics={'records':len(rows),'manual_channel_history_certificate_mismatches':sum(len(r['manual_channel_history_certificate_mismatch'])for r in rows),'false_safe_frames':sum(len(r['false_safe_frames'])for r in rows),'left_only_false_safe':sum(len(r['negative_false_safe']['left_only'])for r in rows),'mid_only_false_safe':sum(len(r['negative_false_safe']['mid_only'])for r in rows)},local_records=str(O),execution_notes=['An initial one-second tool timeout interrupted the first build before any result; complete reruns succeeded.'],cases=rows,failures=failures,conclusion='See actual status; negative controls deliberately retain unsafe channel omission/cancellation. This is not a fidelity-over-1x or output equivalence acceptance.',limitations=['Actual API has one shared knee; independent per-channel knees cannot be supplied and are not claimed tested.','Detector and actual interpolator evaluated framewise at 48kHz; block planner groupings, alternate rates and nonfinite inputs untested.','Finite corpus only; no universal causality/safety proof, CPU timing, listening or hardware claims.','Auto/fixed full records are raw descriptive measurements, not an equivalence gate.','Uses existing private DSP Lab APIs unchanged; no new generic mechanism introduced.'],artifact=str(H/'run.py'))
write_json(H/'result.json',result);print(result['status'],result['scalar_metrics'])
