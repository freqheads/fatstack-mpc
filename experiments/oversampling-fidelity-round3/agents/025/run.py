from pathlib import Path
import sys,math,json,hashlib,importlib.util
import numpy as np
from dsp_lab.provenance import sha256,write_json,toolchain
from dsp_lab.workspace import audio_workspace
here=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('certificate',here/'curvature_certificate.py'); m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
# Normalized 17-point window with an 18-slot aligned support.
off=np.arange(-8,10); kernels=[]
for p in range(9):
    t=off-p/8; h=np.sinc(t)*np.where(abs(t)<=8,.5+.5*np.cos(np.pi*t/8),0);h/=sum(h);kernels.append(h)
kernels=np.array(kernels);dn,an,dc=m.support_norms(kernels)
rng=np.random.default_rng(2503);N=1024;t=np.arange(N);rows=[];fail=[];inputhash=hashlib.sha256()
ops={'candidate_input_fir_dots':0,'candidate_clip_calls':0,'reference_clip_calls':0,'history_extrema_elements':0,'accepted_nonlinear_odd_interpolations':0,'candidate_odd_input_fir_dots':0}
def clip(x,k):
    a=abs(x)
    if a<=k:return x
    return math.copysign(k+(1-k)*math.tanh((a-k)/(1-k)),x) if k<1 else math.copysign(1,x)
for name,base in [('tiny',1e-7*np.sin(.13*t)),('dc',np.ones(N)*.94),('biased_noncrossing',.945+.0001*np.sin(.33*t)),('knee',.9+.015*np.sin(.11*t)),('hot',1.2*np.sin(.9*t)),('transients',rng.normal(0,.4,N)*(t%73<3)),('tiny_history_wake',np.where(t<256,0,np.where(t<512,.97,1e-8)))]:
    for controls in ['fixed','Color_gain_events']:
        stereo=np.stack([base,base*.997+np.roll(base,3)*.003]);stereo[:,:32]=0;stereo[:,-64:]=0
        xx=np.pad(stereo,((0,0),(9,10)));k=np.ones(N)*.94;g=np.ones(N)
        if controls!='fixed':k=.9+.1*(.5+.49*np.sin(.047*t));g=.8+.2*np.cos(.07*t);k[512:544]=.99999;g[512:544]=.3
        inputhash.update(stereo.tobytes());inputhash.update(k.tobytes());inputhash.update(g.tobytes())
        accepted=0;maxerr=0.;maxbound=0.;rejected=0;outpeak=0.;ratios=[]
        # Controls held within base sample, varying across base samples; conservatively span whole block.
        for start in range(0,N,32):
            end=min(start+32,N);kr=float(np.ptp(k[start:end]));gr=float(np.ptp(g[start:end]));kg=float(np.max(k[start:end]));gm=float(np.max(abs(g[start:end])))
            M=4/(3*math.sqrt(3)*(1-kg))
            for ch in range(2):
                hist=xx[ch,start:end+18];lo=float(min(hist));hi=float(max(hist));ops['history_extrema_elements']+=len(hist)
                B=m.bound((hi-lo)/2,(hi+lo)/2,dn,an,dc,M,kr,gr,gm);use=bool(B<=1e-5);maxbound=max(maxbound,B)
                accepted+=use;rejected+=not use
                # Candidate processing precedes reference and computes no odd input points when accepted.
                candidate=[];reference=[]
                for i in range(start,end):
                    window=xx[ch,i:i+18]
                    points=[None]*9
                    phases=range(0,9,2) if use else range(9)
                    for p in phases:
                        points[p]=g[i]*clip(float(np.dot(kernels[p],window)),float(k[i]));ops['candidate_input_fir_dots']+=1;ops['candidate_clip_calls']+=1
                        if p%2:ops['candidate_odd_input_fir_dots']+=1
                    if use:
                        for p in (1,3,5,7):points[p]=(points[p-1]+points[p+1])/2;ops['accepted_nonlinear_odd_interpolations']+=1
                    candidate.append(points[:8])
                # Independent oracle only after candidate block complete; never used for decisions.
                for i in range(start,end):
                    reference.append([g[i]*clip(float(np.dot(kernels[p],xx[ch,i:i+18])),float(k[i])) for p in range(8)]);ops['reference_clip_calls']+=8
                err=np.abs(np.array(candidate)-reference);E=float(np.max(err));maxerr=max(maxerr,E)
                outpeak=max(outpeak,float(np.max(abs(np.mean(candidate,axis=1)-np.mean(reference,axis=1)))))
                if use and E>B+1e-12:fail.append({'case':name,'controls':controls,'channel':ch,'start':start,'bound':B,'error':E})
        rows.append({'case':name,'controls':controls,'accepted_channel_blocks':accepted,'rejected_channel_blocks':rejected,'max_phase_error':maxerr,'max_output_error':outpeak,'max_prospective_bound':maxbound})
with audio_workspace() as scratch:
    p=scratch/'records.json';write_json(p,rows);recordhash=sha256(p)
write_json(here/'result.json',{'worker_id':'025','question':'Prospective 4-evaluation versus 8-phase curvature and interpolation-support certificate','kind':'bounded numerical certificate and falsification','status':'isolated_certificate_passed_limited_opportunity' if not fail else 'certificate_falsified','method':'Full-support phase-defect bounds plus global C2 shifted-tanh curvature; range detector precedes processing; odd work omitted only on certificate acceptance; separate offline oracle follows candidate. Changed 4-evaluation reconstruction topology, not existing fixed4.','commands':['PYTHONPATH="/Users/cnolet/Documents/New project 2/fatstack-cmsis-study/dsp-lab/src" /private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-fidelity-round3/agents/025/run.py'],'hashes':{'sources':{p.name:sha256(p) for p in [here/'run.py',here/'curvature_certificate.py',here/'FROZEN.md',here/'CONTRACT.md',here/'dsp-lab.patch']},'input_sha256':inputhash.hexdigest(),'records_sha256':recordhash,'binary':None,'shared_dependency':toolchain(),'shared_files':{str(Path(__import__('dsp_lab.provenance',fromlist=['']).__file__)):sha256(Path(__import__('dsp_lab.provenance',fromlist=['']).__file__)),str(Path(__import__('dsp_lab.workspace',fromlist=['']).__file__)):sha256(Path(__import__('dsp_lab.workspace',fromlist=['']).__file__))},'kernel_sha256':hashlib.sha256(kernels.tobytes()).hexdigest()},'metrics':{'records':len(rows),'accepted_channel_blocks':sum(r['accepted_channel_blocks'] for r in rows),'rejected_channel_blocks':sum(r['rejected_channel_blocks'] for r in rows),'certificate_violations':len(fail),'max_phase_error':max(r['max_phase_error'] for r in rows),'max_output_error':max(r['max_output_error'] for r in rows),'physical_operations':ops,'block_bound_calls':896,'range_minmax_comparisons_upper':89600,'control_range_scans':1792,'candidate_endpoint_slots':28672,'candidate_phase_output_slots':229376,'output_mean_additions_per_candidate':200704,'candidate_vs_eightphase_call_reduction':1-ops['candidate_clip_calls']/ops['reference_clip_calls'],'support_defect_l1':dn,'support_adjacent_l1':an},'records':rows,'failures':fail,'execution_failures':[{'stage':'initial report serialization','reason':'numpy int64 acceptance counter was not JSON serializable','resolution':'convert decision to Python bool before accumulation; full rerun passed'}],'conclusion':'Certificate avoids actual odd interpolation and nonlinear work on accepted blocks; conservative global curvature and control ranges often deny reductions. No quality-over-1x or total-plugin performance established.','limitations':['Synthetic windowed-sinc interpolation and boxcar output; not production filters or full compressor.','Four-evaluation plus next endpoint needs one extra endpoint and offline lookahead; product latency not validated.','Float64 only; arithmetic slack numerically tested, not formal Float32/FMA proof.','Range scan, controls and support bound overhead count; no CPU timing or speed claim.','No new 1x quality comparison, independent converged reference, hardware or listening.','Prior R2 block failures not reproduced by full plugin; no claim they are fixed.'],'runnable_artifact':str(here/'run.py'),'private_staged_api':'/private/tmp/fatstack-r3-025/dsp-lab/src/dsp_lab/curvature_certificate.py'})
print(json.dumps(json.load(open(here/'result.json'))['metrics'],indent=2))
