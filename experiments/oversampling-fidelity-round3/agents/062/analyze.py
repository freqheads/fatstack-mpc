from pathlib import Path
import json,numpy as np
from dsp_lab.provenance import sha256,write_json
P=Path(__file__).resolve().parent;W=Path('/private/tmp/fatstack-r3-062');r=json.load(open(P/'result.json'));z=np.load(W/'records.npz');comparisons=[]
def key(a,kind=None,m=1,variant=None):return f"{variant or a['variant']}_{kind or a['kind']}_{a['rate']}_{a['context']}_{a['lifecycle']}_{a['factor']}_{m}"
def metric(a,b):
 d=a.astype(float)-b.astype(float);return {'peak':float(abs(d).max()),'rms':float(np.sqrt(np.mean(d*d))),'unequal_words':int(np.count_nonzero(a.view('u4')!=b.view('u4')))}
for a in r['scalar_metrics']:
 a.pop('wet_vs_same_path_fixed1x',None)
 wet=z[key(a)];dry=z[key(a,m=0)];H=np.fft.rfft(wet[:,0].astype(float));D=np.fft.rfft(dry[:,0].astype(float));freq=np.fft.rfftfreq(len(wet),1/a['rate']);band=(freq>=40)&(freq<=min(20000,20000*a['rate']/48000))&(abs(D)>1e-15);phase=np.angle(H[band]/D[band],deg=True)
 a['wet_vs_measured_dry_wrapped_phase_deg_max_abs']=float(abs(phase).max())
 for p in a['points']:
  k=int(np.argmin(abs(freq-p['hz'])));ratio=H[k]/D[k];p['wet_vs_measured_dry_phase_deg']=float(np.angle(ratio,deg=True));p['wet_vs_measured_dry_db']=float(20*np.log10(max(abs(ratio),1e-300)))
 if a['kind']=='adaptive':comparisons.append({'variant':a['variant'],'rate':a['rate'],'context':a['context'],'lifecycle':a['lifecycle'],'factor':a['factor'],'adaptive_vs_matchedfixed':{str(m):metric(z[key(a,m=m)],z[key(a,kind='fixed',m=m)]) for m in [0,.5,1]}})
r['matched_fixed_comparisons']=comparisons
r['method']['mix_lifecycle']='Inherited ABI constructor sets Mix100 before mains-on; this probe sets target0/50/100 immediately after mains-on. All primary records retain smoothing and startup. Settled impulse follows preceding silence in same fresh instance.'
r['method']['neutral_definition']='Fatness0, Color0, Gain0; does not assert flat wet EQ or eliminate inherited output trim. Controlled Fatness40 Color25 Gain-3. AutoGainoff.'
r['method']['dry_gate_interpretation']='Delayed-input gate is a deliberately tested startup hypothesis, not a promise that changing Mix after activation bypasses smoothing. All failures remain; settling is explicitly secondary.'
r['method']['frequency_interpretation']='FFT ratios of complete impulse records; at nonlinear/startup time-varying operating points these are finite-probe spectral ratios, not general LTI transfer functions.'
r['conclusion']='All192 half-mix endpoint reconstruction tests pass1e-6 (max9.313e-10). All96 raw startup dry-delay hypotheses fail1e-7; all96 silence-delayed secondary cases pass (max3.818e-15). StartupMix smoothing and inherited44.1kHP behavior remain explicit. Relative1x passband phase/magnitude changes are measured without fitting; no fidelity acceptance inferred.'
r['limitations']+=['No zero-input subtraction was applied; startup spectral ratios retain any autonomous startup output and therefore cannot be called an impulse response of an LTI system.','Dry/wet phase is directly retained; matching impulse peak does not certify phase or lookahead.']
r['hashes'][str(P/'analyze.py')]=sha256(P/'analyze.py');r['commands'].append([' /private/tmp/fatstack-1.3-release-venv/bin/python'.strip(),str(P/'analyze.py')]);write_json(P/'result.json',r)
print('matched comparisons',len(comparisons),'max fixed difference',max(v['peak']for c in comparisons for v in c['adaptive_vs_matchedfixed'].values()))
