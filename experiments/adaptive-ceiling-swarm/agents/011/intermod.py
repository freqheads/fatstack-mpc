"""Plugin-specific inharmonic two-tone fidelity panel; no CPU measurements."""
import sys, json, hashlib
from pathlib import Path
from types import SimpleNamespace
import numpy as np
from dsp_lab import signals
from dsp_lab.metrics import harmonic_levels, band_energy_db
from dsp_lab.provenance import sha256, write_json

ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'experiments/adaptive-oversampling'))
import run_study as study
OUT=Path('/private/tmp/fatstack-swarm-011')
BASE=Path('/private/tmp/fatstack-stable-island-final')
LIBS={'128x':Path('/private/tmp/fatstack-swarm-005/128.dylib'),
      '64x':Path('/private/tmp/fatstack-swarm-005/64.dylib'),
      **{f'{k}x':BASE/'island.dylib' for k in (1,2,4,8)},'Auto':BASE/'auto.dylib'}

def main():
    rate=48000; block=128; seconds=.8
    rows=[]
    for name,f1,f2 in [('wide',617.31,10313.17),('upper',11017.13,14009.71)]:
      for label,amplitude,controls in [('quiet',.015,[30,20,-6]),('driven',.35,[85,80,9])]:
        t=signals.time_axis(rate,round(seconds*rate))
        v=signals.tone(t,f1,amplitude)+signals.tone(t,f2,amplitude*.83)
        v[t<.04]=0;v[t>.68]=0
        x=signals.stereo(v,-v*.73)
        ys={};traces={}
        for mode,lib in LIBS.items():
          policy=mode if mode in ('1x','2x','4x','8x') else '8x'
          ys[mode],traces[mode]=study.render(SimpleNamespace(output=BASE,plugin=lib),x,rate,block,controls,policy)
          np.save(OUT/f'{name}-{label}-{mode}.npy',ys[mode])
        # Named folded third-order products are diagnostic projections, not an alias-only decomposition.
        products={}
        for product,f in [('2f2-f1',2*f2-f1),('2f1-f2',2*f1-f2),('2f1+f2',2*f1+f2),('2f2+f1',2*f2+f1)]:
          folded=abs((f+rate/2)%rate-rate/2)
          products[product]=folded
        result={'probe':name,'level':label,'frequencies_hz':[f1,f2],'tone_peak_amplitudes':[amplitude,amplitude*.83],
                'controls':controls,'input_sha256':hashlib.sha256(x.tobytes()).hexdigest(),'modes':{},
                'reference_64_vs128_complete':study.score(ys['128x'],ys['64x'],rate)}
        for mode,y in ys.items():
          m=study.score(ys['128x'],y,rate)
          # Secondary steady region 0.35--0.65s, independently labeled; whole-record scores remain primary.
          a,b=round(.35*rate),round(.65*rate)
          residual=y.astype(float)-ys['128x'].astype(float)
          bands=band_energy_db(residual[a:b],rate,[0,2000,8000,16000,24001],nperseg=2048,noverlap=1024,power_floor=1e-30)
          projections={p:{'frequency_hz':f,'output_left_dbfs':harmonic_levels(y,f,rate,start_frame=a,stop_frame=b,max_harmonics=1)[0],
                              'residual_left_dbfs':harmonic_levels(residual,f,rate,start_frame=a,stop_frame=b,max_harmonics=1)[0]} for p,f in products.items()}
          result['modes'][mode]={'whole_record':m,'selection':traces[mode],
              'output_sha256':hashlib.sha256(y.tobytes()).hexdigest(),
              'steady_residual_band_mean_power_db':(10*np.log10(np.mean(10**(bands/10),axis=(1,2)))).tolist(),
              'steady_folded_third_order_projections':projections}
        one=result['modes']['1x']['whole_record']['residual_rms_dbfs']
        for mode,data in result['modes'].items():
          data['whole_record_rms_improvement_over1x_db']=one-data['whole_record']['residual_rms_dbfs']
        rows.append(result)
        print(name,label,{k:round(v['whole_record_rms_improvement_over1x_db'],3) for k,v in result['modes'].items()},flush=True)
    report={'worker_id':'011','question':'Does limiter-only oversampling improve inharmonic two-tone reference fidelity versus1x?',
      'kind':'experiment','status':'measured','method':'Four actual stereo plugin renders per mode;48kHz,128-frame callbacks,0.8s,new instance, no control events. Complete record includes40ms initial silence and120ms tail; no fitted gain/delay, no normalization. Secondary0.35--0.65s Hann product projections and STFT residual bands are separate.',
      'commands':['/private/tmp/fatstack-1.3-release-venv/bin/python experiments/adaptive-ceiling-swarm/agents/011/intermod.py'],
      'reference':'exploratory same-topology128x limiter island; compare64x on each exact input; common finite-FIR bias remains',
      'band_edges_hz':[0,2000,8000,16000,24001], 'binaries':{k:{'path':str(v),'sha256':sha256(v)} for k,v in LIBS.items()},
      'host_sha256':sha256(BASE/'host'),'script_sha256':sha256(Path(__file__)),
      'sources':{str(p):sha256(ROOT/p) for p in [Path('mpc-skin/plugins/Fatstack/src/LimiterIsland.h'),Path('experiments/stable-oversampling/auto_host.cpp'),Path('experiments/adaptive-oversampling/run_study.py')]},
      'cases':rows,'limits':['No listening, hardware or CPU claims.','Reference is exploratory and shared-filter bias is not excluded.','Folded-product bins contain legitimate intermodulation plus possible aliases/leakage; they are not isolated alias-power estimates.','Four short synthetic cases are a finite panel, not universal fidelity or inaudibility proof.']}
    report['conclusions']={'improvement_range_db':{mode:[min(r['modes'][mode]['whole_record_rms_improvement_over1x_db'] for r in rows),max(r['modes'][mode]['whole_record_rms_improvement_over1x_db'] for r in rows)] for mode in ['2x','4x','8x','Auto']},'reference_64_vs128_screen_passes':sum(r['reference_64_vs128_complete']['screen_pass'] for r in rows)}
    write_json(Path(__file__).with_name('result.json'),report)

if __name__=='__main__':main()
