"""Fatstack-specific frozen coefficient and reference-policy audit."""
import sys,json,re,hashlib
from pathlib import Path
import numpy as np
sys.path.insert(0,'/private/tmp/fatstack-r4-077/dsp-lab/src')
from dsp_lab.complex_response import fir_response,complex_reference_error
from dsp_lab.constrained_fir import phase_constrained_lowpass
from dsp_lab.provenance import sha256,write_json
P=Path(__file__).resolve().parent;T=Path('/private/tmp/fatstack-r4-077')
inputs=[T/'GuardbandCoefficients.h',T/'physical-coefficients.json',Path(__file__),T/'dsp-lab/src/dsp_lab/complex_response.py',T/'dsp-lab/src/dsp_lab/constrained_fir.py']
plan={'worker':'077','rate':44100,'factors':[2,4,8],'frequencies_hz':[18375,20000],'reference':'unit magnitude analytical32base-frame delay, no fitting','fixed_postgain_db':-.1,'directional_controls':['analytically delayed identity','mute','0.75 times delayed identity'],'scope':'isolated direct complex FIR baseband pair only; no audio, timing or full-plugin claim','frozen_input_hashes':{str(p):sha256(p) for p in inputs}}
write_json(P/'PLAN.json',plan)
base=np.array([float.fromhex(s[:-1]) for s in re.findall(r'-?0x[0-9a-f.]+p[+-][0-9]+f',(T/'GuardbandCoefficients.h').read_text())],dtype=np.float32)
assert base.size==257
physical,solver=phase_constrained_lowpass(257,8,20000/44100,24100/44100)
physical=physical.astype(np.float32)
archived=np.array(json.loads((T/'physical-coefficients.json').read_text())['44100'],dtype=np.float32)
assert np.array_equal(physical,archived),'physical plan coefficient reproduction failure'
f=np.array(plan['frequencies_hz']);delay=np.exp(-2j*np.pi*f/44100*32);post=10**(-.1/20)
def encode(z):return [[float(v.real),float(v.imag)] for v in z]
rows=[]
for factor in plan['factors']:
    responses={};record={'factor':factor,'responses':{}}
    for name,proto in [('corrected_cmsis_coefficients',base),('physical_plan',physical)]:
        stride=8//factor;h=(proto[::stride].astype(np.float64)*stride).astype(np.float32)
        H=fir_response(h,f,44100*factor);pair=H*H*post;responses[name]=pair
        # Independent maintained SciPy direct evaluation is a numerical cross-check.
        from scipy.signal import freqz
        _,other=freqz(h.astype(float),worN=f,fs=44100*factor)
        assert np.max(np.abs(H-other))<1e-12
        record['responses'][name]={'coefficients_sha256':hashlib.sha256(h.astype('<f4').tobytes()).hexdigest(),'pair_complex':encode(pair),'pair_magnitude_db':(20*np.log10(abs(pair))).tolist(),'analytical_delay_removed_phase_radians':np.angle(pair/delay).tolist(),'desired_unity_reference_error':complex_reference_error(delay,pair)}
    controls={'delayed_identity':delay,'mute':np.zeros(2,dtype=complex),'attenuation_0_75':.75*delay,**responses}
    record['reference_sensitivity']={target:{name:complex_reference_error(reference,value) for name,value in controls.items()} for target,reference in [('desired_delayed_unity',delay),('corrected_baseline_as_reference',responses['corrected_cmsis_coefficients']),('physical_plan_as_reference',responses['physical_plan'])]}
    old=abs(responses['corrected_cmsis_coefficients']-delay);new=abs(responses['physical_plan']-delay)
    record['desired_direction_improvement_db']=(20*np.log10(old/new)).tolist()
    record['physical_magnitude_closer_to_unity_each_probe']=(abs(20*np.log10(abs(responses['physical_plan'])))<abs(20*np.log10(abs(responses['corrected_cmsis_coefficients'])))).tolist()
    rows.append(record)
checks=[]
for action in [lambda:fir_response([],f,44100),lambda:fir_response([1],[23000],44100),lambda:fir_response([float('nan')],f,44100),lambda:complex_reference_error([1],[1,2]),lambda:complex_reference_error([],[])]:
    try:action();checks.append(False)
    except ValueError:checks.append(True)
assert all(checks)
result={'status':'complete','worker':'077','plan':plan,'physical_reproduces_043_exact_float32':True,'rows':rows,'invalid_input_rejections':checks,'failures':['Physical-plan isolated engineering gates remain failed in043; no acceptance threshold changed.','Improved magnitude at two frequencies is not alias rejection or nonlinear whole-plugin fidelity.','Identity has zero desired-reference error here although it provides no anti-alias filtering; reference choice is decisive.'],'limits':['Float32 coefficients analyzed using Float64/complex128, not actual CMSIS arithmetic.','Pair H(f)^2 is the direct fundamental baseband transfer, excluding interpolation images that fold through decimation.','No clipper, complete stereo record, automation/startup/tails, actual MPC, CPU or listening evidence.','Known8kColor and44.1kstartup failures remain untouched.'],'commands':['OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1 /private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-efficiency-round4/agents/077/run.py'],'hashes':{str(p):sha256(p) for p in inputs},'jobs_remaining':False}
write_json(P/'result.json',result)
for row in rows:print(json.dumps({'factor':row['factor'],'baseline_db':row['responses']['corrected_cmsis_coefficients']['pair_magnitude_db'],'physical_db':row['responses']['physical_plan']['pair_magnitude_db'],'improvement_db':row['desired_direction_improvement_db']}))
