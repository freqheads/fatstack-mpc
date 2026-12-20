#!/usr/bin/env python3
"""Validate a two-HP-only gate regime before attempting HP2 identification."""
import argparse
import ctypes
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

import numpy as np
from scipy.io import wavfile

PROJECT=Path(__file__).resolve().parents[1]
ROOT=PROJECT/'measurements/refinement-v6-2026-12-15/hp-identification/hp2-isolation'
HP1=ROOT.parent/'hp1-isolation'
HOST=PROJECT/'build-mac/FatstackRender_artefacts/Release/FatstackRender'
REFERENCE=Path('/Library/Audio/Plug-Ins/VST3/SausageFattener.vst3')
RATES=(48000,96000)
THRESHOLD=float.fromhex('0x1.4f8bp-17')


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def dump(path,value):Path(path).write_text(json.dumps(value,indent=2,allow_nan=False)+'\n')


def generate():
    ROOT.mkdir(parents=True,exist_ok=False)
    freeze=HP1/'fresh/COEFFICIENT-FREEZE.json'
    dump(ROOT/'DECLARATION.json',{
      'scope':'New causal gate preflight after HP1 identification; no coefficient claim until guard controls pass.',
      'hp1_freeze_sha256':sha(freeze),'threshold':THRESHOLD,
      'guard':'Right15Hz sine amplitude4e-5 plus1e-12DC; nominal HP1 output1.9e-5 keepsHP2awake, HP2 output4.4e-6 permits C0/gain/makeup/limiter sleep. Validate measured and reconstructed levels rather than assume.',
      'timing':'0.2second periodic inputs, twelve warmup cycles(2.4seconds), recorded cycle0.2seconds, block64, F0/C0/Gain0 throughout warmup.',
      'inputs':['quiet guard with leftDC2^-22','quiet guard with same leftDC plus2^-17 impulse midcycle','positive active control with right amplitude4e-4'],
      'downstream_controls':'At recorded frame0 only, change Color→100, Gain→+24dB, Fatness→100, or allthree. Require complete quiet-guard waveforms bitwise unchanged; active control must exhibit a difference. Warmup initial parameters remainF0/C0/Gain0 in every case.',
      'hp1_reconstruction':'Frozen nested-FMA DFI and exact bits; original stage sleeps until a64frame chunk first exceeds public input floor, then stays awake under guard. Simulate all13cycles from zero state.',
      'stopping':'If raw quiet controls differ or input/output activity boundaries fail, report and stop without HP2 coefficient inference. No grid expansion or production edits.'})
    cases=[{'name':'base','parameters':{'0':0,'1':0,'2':.5}}]
    for name,parameters in [('sleep_color',{'1':1}),('sleep_gain',{'2':1}),('sleep_fatness',{'0':1}),('sleep_all',{'0':1,'1':1,'2':1})]:
        cases.append({'name':name,'parameters':{'0':0,'1':0,'2':.5},'events':[{'frame':0,'parameters':parameters}]})
    dump(ROOT/'plan.json',{'cases':cases})
    for rate in RATES:
        directory=ROOT/f'input-{rate}';directory.mkdir();frames=rate//5;records=[]
        for name,amplitude,pulse in [('guard',4e-5,False),('pulse',4e-5,True),('active_control',4e-4,False)]:
            audio=np.empty((frames,2),np.float32);audio[:,0]=np.float32(2**-22)
            if pulse:audio[frames//2,0]+=np.float32(2**-17)
            audio[:,1]=(1e-12+amplitude*np.sin(2*np.pi*15*np.arange(frames)/rate)).astype(np.float32)
            path=directory/(name+'.wav');wavfile.write(path,rate,audio)
            records.append({'file':path.name,'sha256':sha(path),'pulse_onset':frames//2 if pulse else None})
        dump(directory/'INPUTS.json',{'sample_rate':rate,'frames':frames,'files':records})
    print('Declared HP2 gate preflight.',flush=True)


def render():
    for rate in RATES:
        output=ROOT/f'reference-{rate}';assert not output.exists()
        command=[str(HOST),'--plugin',str(REFERENCE),'--input',str(ROOT/f'input-{rate}'),'--output',str(output),
                 '--plan',str(ROOT/'plan.json'),'--sample-rate',str(rate),'--block-size','64','--warmup-cycles','12']
        with (ROOT/f'reference-{rate}.log').open('w') as log:result=subprocess.run(command,stdout=log,stderr=subprocess.STDOUT)
        dump(ROOT/f'provenance-{rate}.json',{'command':command,'exit_code':result.returncode,
             'outputs_sha256':{str(path.relative_to(ROOT)):sha(path) for path in output.rglob('*') if path.is_file()}})
        result.check_returncode();print('Rendered HP2 preflight',rate,flush=True)


def analyze():
    destination=ROOT/'preflight';destination.mkdir(exist_ok=False)
    kernel=HP1/'causal-realization/arithmetic.cpp';shutil.copy2(kernel,destination/'arithmetic.cpp')
    bridge=r'''
#include "arithmetic.cpp"
extern "C" __attribute__((visibility("default")))
void hp1(int frames,const float* input,float* output,const double* coefficients,int cycles){
 State states[2];bool awake=false;
 constexpr double threshold=0x1.4f8bp-17;
 for(int cycle=0;cycle<cycles;++cycle)for(int offset=0;offset<frames;offset+=64){
  const int count=(frames-offset<64)?frames-offset:64;
  if(!awake)for(int n=0;n<count;++n)for(int channel=0;channel<2;++channel)
   if(std::abs(double(input[(offset+n)*2+channel]))>threshold)awake=true;
  for(int n=0;n<count;++n)for(int channel=0;channel<2;++channel){
   const double value=awake?step<1>(input[(offset+n)*2+channel],coefficients,states[channel]):input[(offset+n)*2+channel];
   if(cycle+1==cycles)output[(offset+n)*2+channel]=static_cast<float>(value);
  }
 }
}
'''
    (destination/'bridge.cpp').write_text(bridge);library=destination/'libhp1.dylib'
    command=['clang++','-std=c++17','-O3','-ffp-contract=off','-fno-fast-math','-shared','-dynamiclib','-fvisibility=hidden',
             '-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1',str(destination/'bridge.cpp'),'-o',str(library)]
    subprocess.run(command,check=True);api=ctypes.CDLL(str(library)).hp1;fp=ctypes.POINTER(ctypes.c_float);dp=ctypes.POINTER(ctypes.c_double)
    api.argtypes=[ctypes.c_int,fp,fp,dp,ctypes.c_int];api.restype=None
    models=json.loads((HP1/'fresh/COEFFICIENT-FREEZE.json').read_text())['models'];reports=[]
    for rate in RATES:
        rows=[]
        for name in ('guard','pulse','active_control'):
            audio=np.ascontiguousarray(wavfile.read(ROOT/f'input-{rate}'/(name+'.wav'))[1],np.float32)
            intermediate=np.empty_like(audio);coefficients=np.ascontiguousarray(models[str(rate)]['coefficients'],np.float64)
            api(len(audio),audio.ctypes.data_as(fp),intermediate.ctypes.data_as(fp),coefficients.ctypes.data_as(dp),13)
            wavfile.write(destination/f'hp1-input-to-hp2-{rate}-{name}.wav',rate,intermediate)
            base=wavfile.read(ROOT/f'reference-{rate}/base'/(name+'.wav'))[1]
            changes=[]
            for case in ('sleep_color','sleep_gain','sleep_fatness','sleep_all'):
                candidate=wavfile.read(ROOT/f'reference-{rate}/{case}'/(name+'.wav'))[1]
                error=candidate.astype(float)-base.astype(float)
                changes.append({'case':case,'rmse':float(np.sqrt(np.mean(error*error))),
                                'max_abs':float(np.max(abs(error))),'bitwise_equal':bool(np.array_equal(candidate,base))})
            rows.append({'probe':name,'hp1_output_peak':float(np.max(abs(intermediate))),
                         'hp1_right_peak':float(np.max(abs(intermediate[:,1]))),
                         'hp1_samples_above_floor':int(np.count_nonzero(abs(intermediate)>THRESHOLD)),
                         'reference_output_peak':float(np.max(abs(base))),
                         'reference_right_peak':float(np.max(abs(base[:,1]))),
                         'reference_samples_above_floor':int(np.count_nonzero(abs(base)>THRESHOLD)),
                         'downstream_control_changes':changes})
        quiet=[row for row in rows if row['probe']!='active_control'];active=next(row for row in rows if row['probe']=='active_control')
        passed=all(row['hp1_samples_above_floor']>0 and row['reference_samples_above_floor']==0 and
                   all(control['bitwise_equal'] for control in row['downstream_control_changes']) for row in quiet)
        positive=all(not control['bitwise_equal'] for control in active['downstream_control_changes'])
        report={'sample_rate':rate,'rows':rows,'quiet_guard_checks_pass':passed,'active_positive_control_pass':positive,
                'eligible_for_hp2_identification':passed and positive}
        reports.append(report);dump(destination/f'results-{rate}.json',report);print(rate,json.dumps(report),flush=True)
    dump(destination/'SUMMARY.json',{'rates':reports,'both_rates_eligible':all(report['eligible_for_hp2_identification'] for report in reports),
                                    'hp1_kernel_sha256':sha(kernel),'compile_command':command})


def identify():
    destination=ROOT/'identification';destination.mkdir(exist_ok=False)
    assert json.loads((ROOT/'preflight/SUMMARY.json').read_text())['both_rates_eligible']
    dump(destination/'DECLARATION.json',{
      'causal_inputs':'Frozen HP1 reconstruction provides the actual candidate HP2 input; matched guard/pulse outputs constrain direct feedthrough and first two recurrence samples. C0/gain/makeup bypass supported by preflight control changes.',
      'bounded_space':'b0 nearest float from matched pulse onset y/u plus/minus1ULP. For each b0, infer a1 from first adjacent sample with b1=-2b0 and round plus/minus1ULP. For each a1, infer a2 from second adjacent sample and round plus/minus1ULP. At most27sets/rate. b2=b0. No expansion.',
      'arithmetic':'The HP1-identified nested-FMA DFI only; two64frame-gated HP stages simulated from zero over all13cycles. HP1 coefficients/kernel immutable.',
      'scoring':'Complete raw stereo guard and pulse outputs; report all max/RMS/exact counts. Right-only coefficient uniqueness ranks first because left zero-history bias is unresolved. No raw mask or gain/latency adjustment; no whole-plugin claim.',
      'promotion':'Require unique exact right waveform fit before freezing any candidate for new always-nonzero inputs. No product edit; retain left raw discrepancies.'})
    kernel=HP1/'causal-realization/arithmetic.cpp';shutil.copy2(kernel,destination/'arithmetic.cpp')
    bridge=r'''
#include "arithmetic.cpp"
extern "C" __attribute__((visibility("default")))
void cascade(int frames,const float* input,float* output,const double* coefficients,int cycles){
 State states[2][2];bool awake[2]={false,false};constexpr double threshold=0x1.4f8bp-17;
 for(int cycle=0;cycle<cycles;++cycle)for(int offset=0;offset<frames;offset+=64){
  const int count=(frames-offset<64)?frames-offset:64;float values[2][64];
  for(int n=0;n<count;++n)for(int channel=0;channel<2;++channel)values[channel][n]=input[(offset+n)*2+channel];
  for(int stage=0;stage<2;++stage){
   if(!awake[stage])for(int n=0;n<count;++n)for(int channel=0;channel<2;++channel)
    if(std::abs(double(values[channel][n]))>threshold)awake[stage]=true;
   if(awake[stage])for(int n=0;n<count;++n)for(int channel=0;channel<2;++channel)
    values[channel][n]=static_cast<float>(step<1>(values[channel][n],coefficients+stage*5,states[stage][channel]));
  }
  if(cycle+1==cycles)for(int n=0;n<count;++n)for(int channel=0;channel<2;++channel)output[(offset+n)*2+channel]=values[channel][n];
 }
}
'''
    (destination/'bridge.cpp').write_text(bridge);library=destination/'libcascade.dylib'
    command=['clang++','-std=c++17','-O3','-ffp-contract=off','-fno-fast-math','-shared','-dynamiclib','-fvisibility=hidden',
             '-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1',str(destination/'bridge.cpp'),'-o',str(library)]
    subprocess.run(command,check=True);api=ctypes.CDLL(str(library)).cascade;fp=ctypes.POINTER(ctypes.c_float);dp=ctypes.POINTER(ctypes.c_double)
    api.argtypes=[ctypes.c_int,fp,fp,dp,ctypes.c_int];api.restype=None
    models=json.loads((HP1/'fresh/COEFFICIENT-FREEZE.json').read_text())['models'];reports=[]
    tobits=lambda value:int(np.array(np.float32(value)).view(np.uint32))
    frombits=lambda value:float(np.array(value,np.uint32).view(np.float32))
    for rate in RATES:
        onset=rate//10
        u=wavfile.read(ROOT/f'preflight/hp1-input-to-hp2-{rate}-pulse.wav')[1][:,0].astype(float)
        ub=wavfile.read(ROOT/f'preflight/hp1-input-to-hp2-{rate}-guard.wav')[1][:,0].astype(float)
        y=wavfile.read(ROOT/f'reference-{rate}/base/pulse.wav')[1][:,0].astype(float)
        yb=wavfile.read(ROOT/f'reference-{rate}/base/guard.wav')[1][:,0].astype(float)
        delta_u=u[onset:onset+3]-ub[onset:onset+3];delta_y=y[onset:onset+3]-yb[onset:onset+3]
        center=tobits(delta_y[0]/delta_u[0]);candidates=[]
        inputs={name:np.ascontiguousarray(wavfile.read(ROOT/f'input-{rate}'/(name+'.wav'))[1],np.float32) for name in ('guard','pulse')}
        references={name:wavfile.read(ROOT/f'reference-{rate}/base'/(name+'.wav'))[1] for name in ('guard','pulse')}
        for b0_bits in range(center-1,center+2):
            b0=frombits(b0_bits)
            a1_center=tobits((b0*delta_u[1]-2*b0*delta_u[0]-delta_y[1])/delta_y[0])
            for a1_bits in range(a1_center-1,a1_center+2):
                a1=frombits(a1_bits)
                a2_center=tobits((b0*delta_u[2]-2*b0*delta_u[1]+b0*delta_u[0]-a1*delta_y[1]-delta_y[2])/delta_y[0])
                for a2_bits in range(a2_center-1,a2_center+2):
                    a2=frombits(a2_bits)
                    if not(abs(a2)<1 and 1+a1+a2>0 and 1-a1+a2>0):continue
                    hp2=[b0,-2*b0,b0,a1,a2];coefficients=np.ascontiguousarray([models[str(rate)]['coefficients'],hp2],np.float64)
                    rows=[];square=0;right_square=0;sample_count=0;right_count=0;maximum=0;right_max=0
                    for name,audio in inputs.items():
                        output=np.empty_like(audio)
                        api(len(audio),audio.ctypes.data_as(fp),output.ctypes.data_as(fp),coefficients.ctypes.data_as(dp),13)
                        error=output.astype(float)-references[name].astype(float)
                        rows.append({'probe':name,'rmse':float(np.sqrt(np.mean(error*error))),'max_abs':float(np.max(abs(error))),
                                     'exact_samples':int(np.count_nonzero(error==0)),'samples':int(error.size),
                                     'right_rmse':float(np.sqrt(np.mean(error[:,1]**2))),'right_max_abs':float(np.max(abs(error[:,1]))),
                                     'right_exact_samples':int(np.count_nonzero(error[:,1]==0))})
                        square+=float(np.sum(error*error));right_square+=float(np.sum(error[:,1]**2));sample_count+=error.size;right_count+=len(error)
                        maximum=max(maximum,float(np.max(abs(error))));right_max=max(right_max,float(np.max(abs(error[:,1]))))
                    candidates.append({'id':len(candidates),'hp2_coefficients':hp2,'b0_bits':b0_bits,'a1_bits':a1_bits,'a2_bits':a2_bits,
                        'rows':rows,'total':{'rmse':float(np.sqrt(square/sample_count)),'max_abs':maximum,
                                            'right_rmse':float(np.sqrt(right_square/right_count)),'right_max_abs':right_max},
                        'right_raw_exact':right_max==0})
        candidates.sort(key=lambda row:(row['total']['right_rmse'],row['total']['rmse'],row['id']))
        report={'sample_rate':rate,'configuration_count':len(candidates),'direct_delta_input':delta_u.tolist(),
                'direct_delta_output':delta_y.tolist(),'candidates':candidates,'best':candidates[0],
                'right_exact_candidate_ids':[row['id'] for row in candidates if row['right_raw_exact']]}
        reports.append(report);dump(destination/f'results-{rate}.json',report);print(rate,'BEST',json.dumps(candidates[0]),flush=True)
    dump(destination/'SUMMARY.json',{'rates':reports,'both_rates_unique_right_exact':all(len(row['right_exact_candidate_ids'])==1 for row in reports),
                                    'compile_command':command,'kernel_sha256':sha(kernel),'library_sha256':sha(library)})


def fresh():
    destination=ROOT/'fresh';destination.mkdir(exist_ok=False)
    assert json.loads((ROOT/'identification/SUMMARY.json').read_text())['both_rates_unique_right_exact']
    hp1_models=json.loads((HP1/'fresh/COEFFICIENT-FREEZE.json').read_text())['models']
    models={str(rate):{'hp1':hp1_models[str(rate)]['coefficients'],
            'hp2':json.loads((ROOT/f'identification/results-{rate}.json').read_text())['best']['hp2_coefficients']} for rate in RATES}
    library=ROOT/'identification/libcascade.dylib';kernel=ROOT/'identification/arithmetic.cpp';bridge=ROOT/'identification/bridge.cpp'
    freeze={'models':models,'library_sha256':sha(library),'kernel_sha256':sha(kernel),'bridge_sha256':sha(bridge),
            'fresh_seed':2026121549,'warmup_cycles':12,'block':64,
            'inputs':'Four new nonzero HF/background left probes, including random levels, alternating+sparse, positive-offset chirp and alternating-sign random-duration steps. Right15Hz guard has new phases and levels3.75e-5/4.25e-5; each0.2s cycle is exactly3periods.',
            'scope':'Independent coefficient/signal-arithmetic validation, no refit. All raw stereo samples; no alignment/gain fitting/trimming/masking. Quiet zero-history residuals remain retained separately.'}
    dump(destination/'COEFFICIENT-FREEZE.json',freeze)
    api=ctypes.CDLL(str(library)).cascade;fp=ctypes.POINTER(ctypes.c_float);dp=ctypes.POINTER(ctypes.c_double)
    api.argtypes=[ctypes.c_int,fp,fp,dp,ctypes.c_int];api.restype=None
    reports=[]
    for rate in RATES:
        directory=destination/f'input-{rate}';directory.mkdir();frames=rate//5;rng=np.random.default_rng(2026121549+rate)
        signals={'random':rng.uniform(-2**-20,2**-20,frames).astype(np.float32),
                 'alternating_sparse':(np.where(np.arange(frames)%2,-1,1)*2**-21).astype(np.float32)}
        positions=rng.choice(np.arange(64,frames-64),17,replace=False)
        signals['alternating_sparse'][positions]+=rng.choice([-1,1],17)*2**-18
        t=np.arange(frames)/rate;phase=83*t+(17000-83)*t*t/(2*(frames/rate))
        signals['offset_chirp']=(2**-21+2**-22*np.sin(2*np.pi*phase)).astype(np.float32)
        steps=np.empty(frames,np.float32);offset=0;sign=1
        while offset<frames:
            end=min(frames,offset+int(rng.integers(31,158)));steps[offset:end]=sign*float(rng.uniform(2**-22,2**-20));offset=end;sign=-sign
        signals['nonzero_steps']=steps;records=[]
        for index,(name,left) in enumerate(signals.items()):
            left[left==0]=np.float32(2**-30)
            audio=np.empty((frames,2),np.float32);audio[:,0]=left
            amplitude=(3.75e-5,4.25e-5)[index%2];angle=(.37,1.05,2.18,.73)[index]
            audio[:,1]=(1e-12+amplitude*np.sin(2*np.pi*15*np.arange(frames)/rate+angle)).astype(np.float32)
            path=directory/(name+'.wav');wavfile.write(path,rate,audio)
            records.append({'file':path.name,'sha256':sha(path),'zero_input_samples':int(np.count_nonzero(audio==0)),
                            'guard_amplitude':amplitude,'guard_phase_radians':angle})
        dump(directory/'INPUTS.json',{'sample_rate':rate,'seed':2026121549+rate,'files':records})
        output=destination/f'reference-{rate}'
        # Only the baseline case; downstream inactivity was independently checked
        # before coefficient recovery. Changed guards must still stay belowfloor.
        plan=destination/'plan.json'
        if not plan.exists():dump(plan,{'cases':[{'name':'base','parameters':{'0':0,'1':0,'2':.5}}]})
        command=[str(HOST),'--plugin',str(REFERENCE),'--input',str(directory),'--output',str(output),
                 '--plan',str(plan),'--sample-rate',str(rate),'--block-size','64','--warmup-cycles','12']
        with (destination/f'reference-{rate}.log').open('w') as log:result=subprocess.run(command,stdout=log,stderr=subprocess.STDOUT)
        dump(destination/f'provenance-{rate}.json',{'command':command,'exit_code':result.returncode,
             'outputs_sha256':{str(path.relative_to(destination)):sha(path) for path in output.rglob('*') if path.is_file()}})
        result.check_returncode();rows=[];coefficients=np.ascontiguousarray([models[str(rate)]['hp1'],models[str(rate)]['hp2']],np.float64)
        for record in records:
            audio=np.ascontiguousarray(wavfile.read(directory/record['file'])[1],np.float32)
            expected=wavfile.read(output/'base'/record['file'])[1];prediction=np.empty_like(audio)
            api(len(audio),audio.ctypes.data_as(fp),prediction.ctypes.data_as(fp),coefficients.ctypes.data_as(dp),13)
            error=prediction.astype(float)-expected.astype(float)
            rows.append({'probe':record['file'],'rmse':float(np.sqrt(np.mean(error*error))),
                         'max_abs':float(np.max(abs(error))),'exact_samples':int(np.count_nonzero(error==0)),
                         'samples':int(error.size),'reference_peak':float(np.max(abs(expected))),
                         'reference_samples_above_idle_floor':int(np.count_nonzero(abs(expected)>THRESHOLD))})
        report={'sample_rate':rate,'rows':rows,'all_raw_exact':all(row['exact_samples']==row['samples'] for row in rows),
                'model_unchanged':sha(library)==freeze['library_sha256'] and sha(kernel)==freeze['kernel_sha256'] and sha(bridge)==freeze['bridge_sha256']}
        reports.append(report);dump(destination/f'results-{rate}.json',report);print(rate,json.dumps(report),flush=True)
    dump(destination/'SUMMARY.json',{'rates':reports,'all_raw_exact':all(report['all_raw_exact'] for report in reports),
                                    'no_refit':True,'freeze_sha256':sha(destination/'COEFFICIENT-FREEZE.json')})


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('command',choices=('generate','render','analyze','identify','fresh'))
    args=parser.parse_args();globals()[args.command]()


if __name__=='__main__':main()
