"""Sound-specific polynomial feasibility audit, not a runtime FIR implementation."""
from pathlib import Path
import sys,numpy as np
from dsp_lab.provenance import sha256,write_json
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3]
sys.path.insert(0,str(ROOT/'experiments/adaptive-oversampling'))
from run_study import score

def design(length,cutoff,halfband=False):
    k=np.arange(length);t=k-(length-1)/2
    h=2*cutoff*np.sinc(2*cutoff*t)*(.42-.5*np.cos(2*np.pi*k/(length-1))+.08*np.cos(4*np.pi*k/(length-1)))
    if halfband:h[(t!=0)&(t%2==0)]=0
    return h/h.sum()
# This polynomial is the complete fixed8x linear-path coefficient response;
# same reference equation as014/015/017. No delay or gain fitting.
reference=design(257,.46/8)
ref=8*np.convolve(reference,reference)[::8]
rows=[]
for cutoff in (.25,.23):
    lengths=(33,33,65);combined=np.array([1.])
    for i,length in enumerate(lengths):
        h=design(length,cutoff,cutoff==.25)
        spacing=2**(2-i);expanded=np.zeros((length-1)*spacing+1);expanded[::spacing]=h
        combined=np.convolve(combined,expanded)
    equivalent=8*np.convolve(combined,combined)[::8]
    y=np.zeros((1024,2),np.float32);z=y.copy()
    # small stereo impulse keeps the intended clipper in its linear region.
    y[:len(ref)]=ref[:,None]*np.array([.035,-.01295]);z[:len(equivalent)]=equivalent[:,None]*np.array([.035,-.01295])
    rows.append({'stage_lengths':lengths,'stage_cutoff_cycles_per_sample':cutoff,'genuine_halfband':cutoff==.25,'roundtrip_delay_frames':sum((L-1)/2**(i+1) for i,L in enumerate(lengths)),'reference_delay_frames':32,'equivalent_taps':len(equivalent),'coefficient_max_abs_delta':float(np.max(np.abs(ref-equivalent))),'dc_sum_reference':float(ref.sum()),'dc_sum_candidate':float(equivalent.sum()),'impulse_metrics':score(y,z,48000)})
report={'worker_id':'020','question':'Cascaded2x halfband feasibility at fixed32-frame delay against unchanged fixed8x linear reference','kind':'audit','status':'measured','method':'Analytical polynomial cascade and complete1024-frame stereo impulse scoring through DSP Lab-backed existing scorer. Reused014/015/017 reference coefficient construction; explicitly rejects assuming their fused8x coefficients factor into convenient halfband stages. Stage33/33/65 yields32 frames exactly; exact halfband zeros use cutoff.25, separate .23 nonhalfband control retained. No runtime resampler claimed.','commands':['/private/tmp/fatstack-1.3-release-venv/bin/python experiments/adaptive-ceiling-swarm/agents/020/run.py'],'hashes':{'script':sha256(Path(__file__)),'reference_header':sha256(ROOT/'mpc-skin/plugins/Fatstack/src/LimiterIsland.h'),'scorer':sha256(ROOT/'experiments/adaptive-oversampling/run_study.py'),'reuse014':sha256(ROOT/'experiments/adaptive-ceiling-swarm/agents/014/run.py'),'reuse015':sha256(ROOT/'experiments/adaptive-ceiling-swarm/agents/015/run.py'),'reuse017':sha256(ROOT/'experiments/adaptive-ceiling-swarm/agents/017/run.py')},'binary_hashes':{},'results':rows,'conclusions':['Fixed32-frame latency is arithmetically feasible, but neither candidate preserves the selected8x linear response.','True halfband zero-tap savings are incompatible with simply reusing current cutoff.23 stage design; that design is not exact halfband.','No generic runtime changes staged because this coefficient-level gate fails; search would need a new declared reference objective or demonstrated better factorization.'],'limits':['Linear real-arithmetic coefficient audit only; not full plugin output. Float intermediate and nonlinear clipping absent.','No CPU timings or cost claims, hardware, listening or improvement-over1x qualification.','Only two explicitly declared designs; does not rule out all cascaded architectures.','Whole record includes startup and tail, no fitting/omission. Fixed8x topology remains limited reference.']}
write_json(HERE/'result.json',report)
for row in rows:print(row['stage_cutoff_cycles_per_sample'],row['impulse_metrics']['screen_pass'],row['impulse_metrics']['snr_db'],row['impulse_metrics']['residual_peak_dbfs'])
