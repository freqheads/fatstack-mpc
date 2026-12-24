"""FATSTACK prospective input-only holdout. Never loads a plugin or renders outputs."""
from pathlib import Path
import datetime, hashlib, json, os, shutil
import numpy as np
from dsp_lab import signals
from dsp_lab.provenance import sha256, write_json, toolchain
from dsp_lab.workspace import audio_workspace
A=Path(__file__).resolve().parent
P=Path('/private/tmp/fatstack-r3-076')
M=A/'manifest.json'
if M.exists(): raise SystemExit('Frozen manifest exists: do not overwrite')
P.mkdir(exist_ok=True)
recipes=[]
for fs in [8000,44100,48000,96000,192000]:
 for kind in ['fullband','nyquist_stereo','adversarial_highband','transient','silence_wake','color_controls']:
  recipes.append({'id':f'{fs}-{kind}','sample_rate':fs,'kind':kind,'seed':760026+fs,'frames':int(1.5*fs),'active_start':int(.125*fs),'active_end':int(1.125*fs),'dtype':'<f4','channels':2})
plan={'classification':'preparation','frozen_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'chronology':{'known_before_selection':['Root original fixtures and interim candidate outcomes are known to campaign.','20–24 kHz and 22 kHz adverse domain is known; retaining it is adversarial regression, not an unseen-domain claim.'],'fresh_unknown':'These exact recipes, seeds, phase/stereo schedules and their candidate outputs were not evaluated by worker 076 before freeze. No claim that candidate authors have never tested similar frequencies.','evaluation':'Worker 097 must lock candidate source, dependency, flags and binary hashes before first output; retain all cases, failures and any later tuning as non-holdout.'},'recipes':recipes,'ceilings':['1x','2x','4x','8x'],'callback_frames':[1,37,128,511],'controls':{'held':{'Fatness':90,'Color':70,'Gain':6,'Mix':100,'Output':0,'AutoGain':False},'color_controls_events':[{'seconds':.125,'Color':0},{'seconds':.431,'Color':100},{'seconds':.733,'Color':19},{'seconds':1.031,'Color':83}],'event_policy':'Sample-index events floor(seconds*sample_rate), split host callback at exact event; no event rounding. Physical units, adapter mappings and readback must be recorded by 097. Reset fresh instance per complete record; no discarded warmup.'},'acceptance':{'input_invariants':['finite little-endian float32 (N,2)','exact zero prefix and tail','both channels active and non-identical','declared frequencies <= Nyquist; Nyquist exactly uses alternating samples','deterministic regeneration byte-identical'],'evaluation_integrity':['Hash every candidate/source/shared dependency before outputs.','Retain complete startup/events/stereo/silence/tail; no fitted gain/delay, normalization, deletion or trimming.','Record unfitted residual RMS/peak, worst 10ms, channel metrics, passband magnitude/phase, aliases/desired harmonics and transient error separately.','Preserve existing screen thresholds; no threshold relaxation.','Evaluate released1x and kernel-matched fixed1/2/4/8 on same inputs/controls; old8 equivalence alone cannot pass quality goal.'],'quality_over_1x':'Prospective directional engineering screen: for each reference-qualified complete case, candidate RMS error must not exceed 1x; at least one nonlinear case must strictly improve. Report ties and every regression. This is not an approved product or hearing cutoff.','reference':'No presently qualified full-chain oracle is assumed. Require convergence and passband/phase/alias validity per case before claiming fidelity acceptance. Clipper projection cannot qualify upstream compressor aliases. Unqualified cases are inconclusive, never passes.','latency':'32-frame product latency retained. Raw complete records mandatory; analytical compensation only when declared from reference architecture before outputs, separately reported.','promotion':'No production, listening, CPU or MPC acceptance from this preparation. Numeric CPU and audibility thresholds remain unapproved.'},'signal_semantics':{'fullband':'Independent Gaussian channels sigma .31 without normalization; deterministic seeds.','nyquist_stereo':'Alternating +/- .47 left; .499*Fs sine right amplitude .63 and phase .37.','adversarial_highband':'At48k left 22k amplitude .71, right equal .21 components20k/21.3k/23.7k plus exact24k alternating .11. Other rates use frequencies .4166667/.44375/.4583333/.49375 Fs, all belowNyquist. No inaudibility claim.','transient':'Independent gaussian bursts sigma .9 for17/53/131 samples and unequal signed impulses at offsets.','silence_wake':'Three asymmetric tone bursts separated by digital silence; quiet initial amplitude .0001 then1.1 then.6.','color_controls':'Independent noisy two-tone stereo signal with declared Color steps; no model of plugin smoothing.'}}
# Criteria and recipe file is physically written before even generating input arrays.
write_json(A/'plan.json',plan)
rows=[]
with audio_workspace() as scratch:
 for r in recipes:
  fs=r['sample_rate']; n=r['frames']; a=r['active_start']; b=r['active_end']; m=b-a;t=signals.time_axis(fs,m);seed=r['seed'];kind=r['kind']
  if kind=='fullband': z=signals.stereo(signals.normal_noise(.31,m,seed=seed),signals.normal_noise(.31,m,seed=seed+1))
  elif kind=='nyquist_stereo': z=signals.stereo(.47*(-1.)**np.arange(m),.63*np.sin(2*np.pi*.499*fs*t+.37))
  elif kind=='adversarial_highband':
   if fs==48000: z=signals.stereo(signals.tone(t,22000,.71),sum(signals.tone(t,f,.21) for f in [20000,21300,23700])+.11*(-1.)**np.arange(m))
   else: z=signals.stereo(signals.tone(t,fs*11/24,.71),sum(signals.tone(t,fs*f,.21) for f in [5/12,.44375,.49375]))
  elif kind=='transient':
   z=signals.stereo(np.zeros(m),np.zeros(m))
   for j,w in enumerate([17,53,131]):
    k=m*(j+1)//4; z[k:k+w]=signals.stereo(signals.normal_noise(.9,w,seed=seed+j),signals.normal_noise(.9,w,seed=seed+10+j));z[k+211,0]=1.37;z[k+229,1]=-.93
  elif kind=='silence_wake':
   z=signals.stereo(np.zeros(m),np.zeros(m))
   for j,amp in enumerate([.0001,1.1,.6]):
    k=m*j//3; w=m//9;tt=t[:w];z[k:k+w]=signals.stereo(signals.tone(tt,fs*.073,amp),signals.tone(tt,fs*.137,amp*.81))
  else: z=signals.stereo(signals.tone(t,fs*.091,.7)+signals.normal_noise(.09,m,seed=seed),signals.tone(t,fs*.193,.83)+signals.normal_noise(.07,m,seed=seed+3))
  x=np.zeros((n,2),dtype='<f4');x[a:b]=z
  assert x.shape==(n,2) and np.isfinite(x).all() and np.all(x[:a]==0) and np.all(x[b:]==0) and not np.array_equal(x[:,0],x[:,1])
  tmp=scratch/(r['id']+'.npy');np.save(tmp,x);dst=P/tmp.name;shutil.copyfile(tmp,dst)
  assert np.array_equal(np.load(dst),x)
  rows.append({**r,'path':str(dst),'file_sha256':sha256(dst),'raw_sha256':hashlib.sha256(x.tobytes()).hexdigest(),'peak':float(abs(x).max()),'rms':float(np.sqrt(np.mean(x.astype(float)**2))),'nonzero_per_channel':np.count_nonzero(x,axis=0).tolist(),'validation':'passed'})
manifest={'plan_sha256':sha256(A/'plan.json'),'recipe_sha256':sha256(Path(__file__)),'cases':rows,'dependencies':{'toolchain':toolchain(),'numpy':np.__version__,'signals_source':sha256(Path(signals.__file__))},'candidate_outputs_generated':0}
write_json(M,manifest)
write_json(A/'result.json',{'worker_id':'076','question':'Freeze fresh input-only holdout before final candidate selection.','kind':'preparation','classification':'preparation','status':'completed_input_freeze_only','method':'Plan/criteria serialized before arrays; existing DSP Lab signals/provenance/audio_workspace; no plugin loads or candidate renders.','commands':['/private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-fidelity-round3/agents/076/freeze.py'],'hashes':{'plan':sha256(A/'plan.json'),'manifest':sha256(M),'recipe':sha256(Path(__file__)),'shared_dependency':manifest['dependencies']},'scalar_metrics':{'cases':len(rows),'validated_cases':len(rows),'candidate_outputs':0,'rates':5,'callback_sizes_for_later_evaluation':4},'full_failures':[],'conclusion':'30 exact input records frozen; later candidate evaluation belongs to097 after source lock. Preparation is not quality acceptance.','limitations':['Known adversarial domains retained, not independent unseen domains.','No candidate output, CPU timing, hearing, hardware, full-chain reference qualification or promotion.','Not 30 independent algorithms or listening trials.','Control adapter mappings/readback require later validation; automation is sample-index specified.'],'artifact_paths':[str(A/'plan.json'),str(M),str(Path(__file__)),str(P)]})
print(json.dumps({'cases':len(rows),'manifest_sha256':sha256(M),'plan_sha256':sha256(A/'plan.json')}))
