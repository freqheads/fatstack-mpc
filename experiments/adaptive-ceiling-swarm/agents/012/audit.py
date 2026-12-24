"""Bounded broadband attack/whole-record versus coherent spur ranking audit."""
import sys, hashlib, json
from pathlib import Path
from types import SimpleNamespace
import numpy as np
from dsp_lab import signals
from dsp_lab.metrics import db, rms, harmonic_components
from dsp_lab.provenance import sha256, write_json, toolchain
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'experiments/adaptive-oversampling'))
import run_study as study
CAP=Path('/private/tmp/fatstack-stable-island-final')
REF=Path('/private/tmp/fatstack-swarm-005/128.dylib')
def digest(x):return hashlib.sha256(x.tobytes()).hexdigest()
def render(x,rate,controls):
    outputs={}; traces={}
    for mode in ('1x','2x','4x','8x','Auto','128x'):
        library=REF if mode=='128x' else CAP/('auto.dylib' if mode=='Auto' else 'island.dylib')
        outputs[mode],traces[mode]=study.render(SimpleNamespace(output=CAP,plugin=library),x,rate,128,controls,mode if mode in study.POLICIES else '8x')
    return outputs,traces
def main():
    report=dict(worker_id='012',question='Broadband transient versus stationary folded-spur rankings',kind='experiment',status='measured',commands=['/private/tmp/fatstack-1.3-release-venv/bin/python experiments/adaptive-ceiling-swarm/agents/012/audit.py'],toolchain=toolchain(),method={'rate':48000,'block':128,'latency':'declared32 base frames; no fitted alignment','primary':'Every original Float sample, startup/silence/tails included; unchanged score/gates','reference':'Worker005 exploratory128x limiter-only topology; common finite FIR/base-rate nonlinearities preclude absolute fidelity certification','secondary':'10ms input-attack windows shifted by declared32 frames; separate last4096 coherent-tone folded odd3..31 left-channel projections; no fitting'},cases=[])
    report['source_binary_hashes']={str(p):sha256(p) for p in (Path(__file__),Path(study.__file__),CAP/'host',CAP/'island.dylib',CAP/'auto.dylib',REF,ROOT/'mpc-skin/plugins/Fatstack/src/LimiterIsland.h')}
    rate=48000
    for holdout,controls in ((False,[90,95,12]),(True,[90,95,12]),(False,[30,20,-6])):
        x=study.fixture('transient_train',rate,1.35,holdout=holdout)
        ys,traces=render(x,rate,controls); ref=ys['128x']
        starts=[.4,.8,1.2] if not holdout else [.31,.62,.93]
        windows=[(round(v*rate)+32,round((v+.01)*rate)+32) for v in starts]
        row={'probe':'transient_train','holdout':holdout,'controls':controls,'frames':len(x),'input_sha256':digest(x),'attack_windows_frames':windows,'results':{}}
        for mode,y in ys.items():
            attacks=[db(rms(y[a:b].astype(float)-ref[a:b].astype(float))) for a,b in windows]
            row['results'][mode]={'whole_record':study.score(ref,y,rate),'worst_attack_10ms_residual_dbfs':max(attacks),'attack_residual_dbfs':attacks,'output_sha256':digest(y),'selection':traces[mode]}
        row['whole_ranking']=sorted((m for m in ys if m!='128x'),key=lambda m:row['results'][m]['whole_record']['residual_rms_dbfs'])
        row['attack_ranking']=sorted((m for m in ys if m!='128x'),key=lambda m:row['results'][m]['worst_attack_10ms_residual_dbfs'])
        report['cases'].append(row)
    N=4096;k=997;frames=6*N;t=signals.time_axis(rate,frames)
    x=signals.stereo(signals.tone(t,rate*k/N,.5),signals.tone(t,rate*k/N,.395))
    ys,traces=render(x,rate,[90,95,12]);bins={str(h):int(min((h*k)%N,N-(h*k)%N)) for h in range(3,32,2)}
    comps={m:{h:harmonic_components(y,rate*b/N,rate,start_frame=frames-N,stop_frame=frames,max_harmonics=1,channel=0)[0] for h,b in bins.items()} for m,y in ys.items()}
    tone={'probe':'coherent_high_tone','controls':[90,95,12],'input_sha256':digest(x),'frames':frames,'frequency_hz':rate*k/N,'folded_bins':bins,'results':{}}
    for mode,y in ys.items():
        tone['results'][mode]={'whole_record':study.score(ys['128x'],y,rate),'folded_spur_rms_dbfs':db(float(np.sqrt(sum(abs(v)**2/2 for v in comps[mode].values())))),'folded_spur_residual_vs128_dbfs':db(float(np.sqrt(sum(abs(comps[mode][h]-comps['128x'][h])**2/2 for h in bins)))),'output_sha256':digest(y),'selection':traces[mode]}
    tone['whole_ranking']=sorted((m for m in ys if m!='128x'),key=lambda m:tone['results'][m]['whole_record']['residual_rms_dbfs'])
    tone['spur_ranking']=sorted((m for m in ys if m!='128x'),key=lambda m:tone['results'][m]['folded_spur_rms_dbfs'])
    tone['spur_residual_ranking']=sorted((m for m in ys if m!='128x'),key=lambda m:tone['results'][m]['folded_spur_residual_vs128_dbfs'])
    report['tone']=tone
    report['contradictions']=[{'case':i,'whole':r['whole_ranking'],'attack':r['attack_ranking'],'tone_spur':tone['spur_ranking']} for i,r in enumerate(report['cases']) if r['whole_ranking']!=r['attack_ranking'] or r['whole_ranking']!=tone['spur_ranking']]
    report['conclusions']=['Retain whole-record, attack and stationary spur results separately: raw folded-order amplitude includes common base-rate dynamics and is not reference residual.','No tolerance relaxed; same-topology128x is exploratory and no absolute alias-free, listening or character claim follows.']
    report['limits']=['Three synthetic transient records and one stationary tone only; no music, listening, CPU timings, ARM or MPC execution.','Attack windows intentionally secondary; complete records retain all startup and tail samples.','No product changes or hardware operations.']
    write_json(Path(__file__).with_name('result.json'),report)
    print(json.dumps({'transients':[{'whole':r['whole_ranking'],'attack':r['attack_ranking'],'values':{m:[v['whole_record']['residual_rms_dbfs'],v['worst_attack_10ms_residual_dbfs']] for m,v in r['results'].items()}} for r in report['cases']],'tone':{m:[v['whole_record']['residual_rms_dbfs'],v['folded_spur_rms_dbfs']] for m,v in tone['results'].items()},'contradictions':report['contradictions']},indent=2))
if __name__=='__main__':main()
