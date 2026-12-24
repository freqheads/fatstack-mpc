"""Plugin-specific folded-order accounting; generic projections come from DSP Lab."""
import sys, json
from pathlib import Path
from types import SimpleNamespace
import numpy as np
from dsp_lab import signals
from dsp_lab.metrics import db, rms, harmonic_components
from dsp_lab.provenance import sha256, write_json, toolchain
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'experiments/adaptive-oversampling'))
import run_study as study

def main():
    rate=48000; N=4096; k=997; frames=N*6
    t=signals.time_axis(rate,frames)
    x=signals.stereo(signals.tone(t,rate*k/N,.5),signals.tone(t,rate*k/N,.395))
    args=SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=Path('/private/tmp/fatstack-stable-island-final/island.dylib'))
    outputs={}; hashes={}
    for f in (1,2,4,8,32,64):
        args.plugin=Path('/private/tmp/fatstack-stable-island-final/island.dylib') if f<=8 else Path(f'/private/tmp/fatstack-swarm-001/{f}.dylib')
        outputs[f],_=study.render(args,x,rate,128,[90,95,12],f'{f}x' if f<=8 else '8x')
        hashes[str(f)]={'path':str(args.plugin),'sha256':sha256(args.plugin)}
    # At this input frequency all nominal odd orders >=3 are above Nyquist.
    # Folding maps them to coherent bins. Base-rate compressor/controls can also
    # contribute at these bins; therefore use the label folded-order spur.
    orders=range(3,32,2)
    bins={str(h):int(min((h*k)%N,N-(h*k)%N)) for h in orders}
    assert len(set(bins.values()))==len(bins) and k not in bins.values()
    report={'worker_id':'004','question':'Can full-record residual conceal coherent folded alias energy? Demonstrate harmonic/spur accounting on actual plugin tones','kind':'experiment','status':'measured','method':{'rate':rate,'frames':frames,'block':128,'controls_fatness_color_gain':[90,95,12],'frequency_hz':rate*k/N,'tone_bin':k,'coherent_length':N,'secondary_window':[frames-N,frames],'primary':'All stereo Float samples including startup; no fitting/alignment/normalization or omission','secondary':'Last coherent4096 frames, independent exact-frequency DSP Lab projections; no gain/delay fitting. Folded orders3..31, not a complete alias integral.','reference':'Exploratory same-topology64x from worker001; NOT qualified converged reference.','right_amplitude':.395,'left_amplitude':.5},'commands':['/private/tmp/fatstack-1.3-release-venv/bin/python experiments/adaptive-ceiling-swarm/agents/004/audit.py'],'toolchain':toolchain(),'source_binary_hashes':{'audit':sha256(Path(__file__)),'host':sha256(args.output/'host'),'production_limiter':sha256(ROOT/'mpc-skin/plugins/Fatstack/src/LimiterIsland.h'),'worker001_report':sha256(Path(__file__).parents[1]/'001/result.json'),'binaries':hashes},'input_sha256':__import__('hashlib').sha256(x.tobytes()).hexdigest(),'folded_order_bins':bins,'results':{}}
    comps={}
    for f,y in outputs.items():
        comps[f]={h:harmonic_components(y,rate*b/N,rate,start_frame=frames-N,stop_frame=frames,max_harmonics=1,channel=0)[0] for h,b in bins.items()}
    ref=outputs[64]
    for f,y in outputs.items():
        spur_power=sum(abs(v)**2/2 for v in comps[f].values())
        diff_power=sum(abs(comps[f][h]-comps[64][h])**2/2 for h in bins)
        top=sorted(comps[f],key=lambda h:abs(comps[f][h]),reverse=True)[:4]
        report['results'][str(f)]={'whole_record_vs64':study.score(ref,y,rate),'secondary_last_window_residual_dbfs':db(rms(y[-N:].astype(float)-ref[-N:].astype(float))),'secondary_left_folded_order_rms_dbfs':db(float(np.sqrt(spur_power))),'secondary_left_folded_order_residual_vs64_rms_dbfs':db(float(np.sqrt(diff_power))),'top_left_folded_orders':[{'order':int(h),'bin':bins[h],'hz':rate*bins[h]/N,'peak_dbfs':db(abs(comps[f][h])),'real':float(comps[f][h].real),'imag':float(comps[f][h].imag)} for h in top]}
    report['conclusions']=['A raw residual is an energy difference, not an alias-specific metric. Orthogonal coherent components cannot mathematically disappear from an exact whole-record residual, but common-mode spurs in candidate and reference cancel, and whole-record averaging can dilute localized errors.','Folded-order projections are secondary diagnostics and do not change the complete-record gates or establish audibility.','This complete-plugin test includes base-rate nonlinear dynamics; folded-order energy cannot all be attributed to the final clipper. The high-rate limiter reference shares those base-rate mechanisms.']
    report['limits']=['One synthetic coherent high-frequency stereo tone with static controls; no representative material/listening/hardware/CPU.','Worker00132/64 reference fails convergence gates on high-sine cases; no qualified absolute fidelity oracle used.','Finite selected odd orders3..31 exclude other spurs, even-order/transient content and leakage; warmup segment is secondary only.','No product code, gates or production pins changed.']
    write_json(Path(__file__).with_name('result.json'),report)
    print(json.dumps({f:{k:v for k,v in r.items() if k not in ('whole_record_vs64','top_left_folded_orders')}|{'whole_residual_dbfs':r['whole_record_vs64']['residual_rms_dbfs'],'screen_pass':r['whole_record_vs64']['screen_pass']} for f,r in report['results'].items()},indent=2))
if __name__=='__main__':main()
