"""Worker074: FATSTACK spectral-score negative controls, no processing changes."""
from pathlib import Path
import json, hashlib
import numpy as np
from dsp_lab.metrics import rms, db
from dsp_lab.provenance import sha256, write_json
from dsp_lab.workspace import audio_workspace
HERE=Path(__file__).resolve().parent
OUT=Path('/private/tmp/fatstack-r3-074')
SOURCE=Path('/private/tmp/fatstack-r3-final-reference/records.npz')
FS=48000
# Prospective diagnostic gate only, no audibility or product threshold.
PLAN={'desired_component_max_relative_complex_error':0.01,'alias_gate':'no increase over unmodified synthetic baseline','actual_negative_controls':['all samples multiplied by 0.5','rFFT bins >=8 kHz multiplied by 0.1','all samples zero'],'alignment':'entire original stereo raw record; additionally candidate padded by exactly 96 frames and reference padded at end by 96; analytical prior reference offset, no fitted parameters','actual_desired_band_hz':[4000,16000],'warning':'Actual desired-band error is reference-projection error, not a separated alias measurement.'}
write_json(HERE/'plan.json',PLAN)
raw={};synthetic=[];failures=[]
n=48000;t=np.arange(n)/FS
freqs=[1000,11000,17000];amps=[0.5,0.2,0.1];aliases=[7000,19000]
reference=sum(a*np.column_stack([np.sin(2*np.pi*f*t),np.cos(2*np.pi*f*t)]) for a,f in zip(amps,freqs))
alias_signal=sum(a*np.column_stack([np.sin(2*np.pi*f*t+0.3),np.cos(2*np.pi*f*t+0.3)]) for a,f in zip([0.01,0.02],aliases))
baseline=reference+alias_signal
cases={'baseline':baseline,'gain_half':baseline*.5,'hf_loss':None,'mute':np.zeros_like(baseline),'alias_only_reduced':reference+0.1*alias_signal}
z=np.fft.rfft(baseline,axis=0);z[np.fft.rfftfreq(n,1/FS)>=8000]*=.1;cases['hf_loss']=np.fft.irfft(z,n=n,axis=0)
r=np.fft.rfft(reference,axis=0);baseline_alias=None
for name,y in cases.items():
 s=np.fft.rfft(y,axis=0);alias_power=float(sum(np.sum(np.abs(s[f])**2) for f in aliases));desired=[float(np.max(np.abs(s[f]-r[f])/np.abs(r[f]))) for f in freqs]
 if name=='baseline':baseline_alias=alias_power
 row={'case':name,'folded_alias_power':alias_power,'alias_reduction_db':float(10*np.log10(max(alias_power,1e-300)/baseline_alias)),'desired_component_relative_complex_errors':dict(zip(map(str,freqs),desired)),'full_record_error_rms':float(rms(y-reference)),'desired_gate_pass':max(desired)<=.01,'alias_gate_pass':alias_power<=baseline_alias*(1+1e-12)}
 row['joint_gate_pass']=row['desired_gate_pass'] and row['alias_gate_pass'];synthetic.append(row);raw['synthetic_'+name]=y
 if name in ['gain_half','hf_loss','mute'] and row['joint_gate_pass']:failures.append({'unexpected_false_accept':row})
raw['synthetic_reference']=reference
records=np.load(SOURCE);actual=[]
for workload in ['quiet_bass','busy_transients','quiet_to_hot','silence_wake']:
 ref=records[workload+'_reference'];base=records[workload+'_balanced_8x'];raw[workload+'_reference']=ref;raw[workload+'_baseline']=base
 spec=np.fft.rfft(base,axis=0);spec[np.fft.rfftfreq(len(base),1/FS)>=8000]*=.1
 controls={'unmodified':base,'gain_half':base*.5,'hf_loss':np.fft.irfft(spec,n=len(base),axis=0),'mute':np.zeros_like(base)}
 for alignment in ['raw','analytical96']:
  target=ref if alignment=='raw' else np.pad(ref,((0,96),(0,0)))
  R=np.fft.rfft(target,axis=0);f=np.fft.rfftfreq(len(target),1/FS);desired=(f>=4000)&(f<=16000);hf=f>=8000
  for name,y0 in controls.items():
   y=y0 if alignment=='raw' else np.pad(y0,((96,0),(0,0)))
   Y=np.fft.rfft(y,axis=0);error=float(rms(y-target));desired_error=float(np.sqrt(np.sum(abs(Y[desired]-R[desired])**2)/max(np.sum(abs(R[desired])**2),1e-300)))
   row={'workload':workload,'alignment':alignment,'case':name,'full_record_error_rms':error,'desired_4_16k_relative_magnitude_error':float(np.sqrt(np.sum((abs(Y[desired])-abs(R[desired]))**2)/max(np.sum(abs(R[desired])**2),1e-300))),'desired_4_16k_relative_complex_error':desired_error,'hf_power_proxy':float(np.sum(abs(Y[hf])**2)),'input_candidate_sha256':hashlib.sha256(base.tobytes()).hexdigest()}
   actual.append(row)
   if alignment=='raw':raw[workload+'_'+name]=y0
# Explicit comparisons retain adverse metric behavior, never redefine thresholds.
for row in actual:
 b=next(x for x in actual if x['workload']==row['workload'] and x['alignment']==row['alignment'] and x['case']=='unmodified')
 row['hf_power_change_db']=float(10*np.log10(max(row['hf_power_proxy'],1e-300)/max(b['hf_power_proxy'],1e-300)))
 row['full_error_ratio_to_unmodified']=row['full_record_error_rms']/b['full_record_error_rms']
 row['magnitude_error_ratio_to_unmodified']=row['desired_4_16k_relative_magnitude_error']/b['desired_4_16k_relative_magnitude_error']
 row['desired_error_ratio_to_unmodified']=row['desired_4_16k_relative_complex_error']/b['desired_4_16k_relative_complex_error']
 row['rejected_by_increased_full_or_desired_error']=row['full_error_ratio_to_unmodified']>1 or row['desired_error_ratio_to_unmodified']>1
 if row['case']!='unmodified' and not row['rejected_by_increased_full_or_desired_error']:failures.append({'actual_negative_control_not_rejected':row})
with audio_workspace() as scratch:
 p=scratch/'records.npz';np.savez(p,**raw);(OUT/'records.npz').write_bytes(p.read_bytes())
import dsp_lab
binary=Path('/private/tmp/fatstack-r3-balanced/adaptive.dylib')
result={'worker_id':'074','question':'Can spectral metrics reject reduced folded energy obtained by deleting desired HF signal?','kind':'numerical negative control','status':'complete_with_metric_limitations' if not failures else 'completed_with_failures','method':PLAN,'commands':['/private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-fidelity-round3/agents/074/run.py'],'hashes':{'source':sha256(Path(__file__)),'input_records':sha256(SOURCE),'current_candidate_binary':sha256(binary),'shared_dependency_init':sha256(Path(dsp_lab.__file__)),'shared_metrics':sha256(Path(__import__('dsp_lab.metrics',fromlist=['']).__file__)),'shared_provenance':sha256(Path(__import__('dsp_lab.provenance',fromlist=['']).__file__)),'raw_records':sha256(OUT/'records.npz')},'synthetic':synthetic,'actual_current_candidate':actual,'full_failures':failures,'conclusion':'Folded/high-band energy falsely rewards attenuation and muting. The synthetic desired-component joint gate rejects all three controls while accepting alias-only improvement. All 12 analytically aligned actual controls increase full or desired-band complex error. Raw delay-mismatched complex/full error fails to reject 11 of 12 actual controls; retain this metric failure. Magnitude errors are additional diagnostics, not a replacement for phase/delay checks. Actual projection errors do not identify aliases.','limitations':['Synthetic bin-centered nonmusical probes validate metric discrimination, not the nonlinear processor.','Current complete candidate artifacts are reused; binary is hashed, not rerendered.','Existing 128-support reference is a clipper projection retaining upstream aliases and a different cutoff; no absolute full-plugin fidelity claim.','HF spectral attenuation is a noncausal diagnostic negative control, not a proposed production filter.','No CPU, hearing threshold, hardware, music, production or dependency edits.'],'runnable_artifact':str(HERE/'run.py'),'raw_records':str(OUT/'records.npz')}
write_json(HERE/'result.json',result)
print(json.dumps({'status':result['status'],'synthetic':synthetic,'actual_rejections':sum(r['case']!='unmodified' and r['rejected_by_increased_full_or_desired_error'] for r in actual),'actual_controls':sum(r['case']!='unmodified' for r in actual),'failures':failures},indent=2))
