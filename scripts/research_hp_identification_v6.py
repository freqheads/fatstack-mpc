#!/usr/bin/env python3
"""Infer HP coefficient bits from public long-cycle low-frequency transfer."""
import argparse
import hashlib
import itertools
import json
from pathlib import Path
import subprocess

import numpy as np
from scipy.io import wavfile
from scipy.optimize import least_squares

PROJECT=Path(__file__).resolve().parents[1]
ROOT=PROJECT/'measurements/refinement-v6-2026-12-15/hp-identification'
HOST=PROJECT/'build-mac/FatstackRender_artefacts/Release/FatstackRender'
REFERENCE=Path('/Library/Audio/Plug-Ins/VST3/SausageFattener.vst3')
BASELINE=PROJECT/'dist/0.2.5/FATSTACK.vst3'
SOURCE_HASH='6fd286c1f4768fdfc87805a5164559564360b8c59b7d6a594540f39715e1b1ee'
RATES=(48000,96000)
FRAMES=1<<20
SEED=202612152001
GAIN=1.1219635009765625


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def dump(path,value):Path(path).write_text(json.dumps(value,indent=2,allow_nan=False)+'\n')
def binary(plugin):
    matches=[path for path in (plugin/'Contents/MacOS').iterdir() if path.is_file()]
    assert len(matches)==1
    return matches[0]


def generate():
    ROOT.mkdir(parents=True,exist_ok=False)
    assert sha(PROJECT/'plugins/Fatstack/src/Fatstack.cpp')==SOURCE_HASH
    dump(ROOT/'DECLARATION.json',{
      'source_sha256':SOURCE_HASH,'baseline_binary_sha256':sha(binary(BASELINE)),
      'reference_binary_sha256':sha(binary(REFERENCE)),
      'prior':'V5 nominal formula/state grid rejected: broadband and impulse errors worsened. This experiment instead estimates rational coefficients from concentrated LF excitation before selecting a bounded float neighborhood.',
      'training':{'rates':list(RATES),'frames':FRAMES,'seed':SEED,'warmup_cycles':1,'host_block':128,
                  'probes':['phaseA peak0.125','same phaseA peak0.037','independent phaseB peak0.125'],
                  'anchors_hz':'92 log-spaced anchors4..450Hz plus800,2000,5000,15000; nearest exact periodic FFT bins; equal sinusoid amplitudes before peak normalization.'},
      'inference':{'variable':'q=(1-z^-1)/(1+z^-1)/tan(pi*25/rate); real ascending polynomials avoid near-unit-pole z-polynomial cancellation.',
                   'models':{'hp4':{'denominator_order':4,'numerator_powers':[4]},
                             'general4':{'denominator_order':4,'numerator_powers':[0,1,2,3,4]},
                             'hp_c0_6':{'denominator_order':6,'numerator_powers':[4,5,6]}},
                   'algorithm':'Column-scaled real/imaginary linear least squares followed by at most1500 direct complex residual evaluations; fixed relative weight floor0.005. No physical-frequency/Q fit.',
                   'analyses':'Fit each probe using pooled stereo cross transfer and each channel separately; report residuals, stability, singular values, poles, nearest float bits and inter-probe ULP spread.',
                   'C0_uncertainty':'Compare order4 and order6; an additional near-cancelling pole pair is not presumed observable or absent.'},
      'bounded_next_step':{'precondition':'Only consider coefficient bit recovery if the hp4 denominator has stable conjugate pairs and the nearest float a1/a2 values from all three pooled probe fits intersect within +/-1ULP at each rate. Otherwise stop rather than expand.',
                           'denominators':'Intersection of +/-1ULP neighborhoods, at most3^4 combinations/rate.',
                           'numerators':'HP b1=-2*b0,b2=b0; b0 nearest float to(1-a1+a2)/4 plus/minus1ULP; at most3^2 combinations/denominator.',
                           'screen':'Complex transfer selects top8 unique stable coefficient sets/rate before any waveform realization.',
                           'realizations':'BothHPorders; gain before/between/after; C0 omitted or nominal public float-RBJ40Hz/BW1.9 afterHP; floatDFI, FMA-TDFII, doubleDFI. No new formula grid.',
                           'acceptance':'Before fresh freeze, must improve both raw maximum and RMS for every new training probe and every retained v5 probe at both rates. Preserve all regressions. No production adoption without independent heldout validation.'},
      'access':'Public reference audio render/parameter API only. No proprietary source, binary analysis or disassembly. Binary hashes are provenance only.',
      'mutations':'Owned research script/evidence only; no product/core/skin/Git/device edits.'})
    for rate in RATES:
        folder=ROOT/f'input-{rate}';folder.mkdir()
        wanted=np.r_[np.geomspace(4,450,92),800,2000,5000,15000]
        ids=np.unique(np.rint(wanted*FRAMES/rate).astype(int))
        records=[]
        for phase_label,phase_seed,peak in [('phaseA_0125',SEED+rate,.125),('phaseA_0037',SEED+rate,.037),('phaseB_0125',SEED+rate+1,.125)]:
            rng=np.random.default_rng(phase_seed)
            spectrum=np.zeros((FRAMES//2+1,2),complex)
            spectrum[ids]=np.exp(2j*np.pi*rng.uniform(size=(len(ids),2)))
            value=np.fft.irfft(spectrum,n=FRAMES,axis=0)
            value*=peak/np.max(abs(value));audio=value.astype(np.float32)
            path=folder/(phase_label+'.wav');wavfile.write(path,rate,audio)
            records.append({'file':path.name,'sha256':sha(path),'peak':float(np.max(abs(audio))),'phase_seed':phase_seed})
        dump(folder/'INPUTS.json',{'sample_rate':rate,'frames':FRAMES,'frequency_bins':ids.tolist(),
                                  'frequencies_hz':(ids*rate/FRAMES).tolist(),'files':records})
    dump(ROOT/'reference-plan.json',{'cases':[{'name':'F0_C0','parameters':{'0':0,'1':0,'2':.5}}]})
    dump(ROOT/'baseline-plan.json',{'cases':[{'name':'F0_C0','parameters':{'Output':.8,'Fatness':0,'Color':0,'Gain':.5}}]})
    print('Declared rational-identification space; generated three long-cycle probes/rate.',flush=True)


def render(label):
    declaration=json.loads((ROOT/'DECLARATION.json').read_text())
    plugin=REFERENCE if label=='reference' else BASELINE
    assert sha(binary(plugin))==declaration[label+'_binary_sha256']
    for rate in RATES:
        output=ROOT/f'{label}-{rate}';assert not output.exists()
        command=[str(HOST),'--plugin',str(plugin),'--input',str(ROOT/f'input-{rate}'),
                 '--output',str(output),'--plan',str(ROOT/f'{label}-plan.json'),'--sample-rate',str(rate),
                 '--block-size','128','--warmup-cycles','1']
        with (ROOT/f'{label}-{rate}.log').open('w') as log:
            result=subprocess.run(command,stdout=log,stderr=subprocess.STDOUT)
        dump(ROOT/f'provenance-{label}-{rate}.json',{'command':command,'exit_code':result.returncode,
             'plugin_binary_sha256':sha(binary(plugin)),
             'outputs_sha256':{str(p.relative_to(ROOT)):sha(p) for p in sorted(output.rglob('*')) if p.is_file()}})
        result.check_returncode();print('Rendered',label,rate,flush=True)


def ulp_integer(value):
    # a1 is negative and a2 positive; compare same-sign bit neighborhoods only.
    return int(np.array(np.float32(value)).view(np.uint32))


def fit_model(frequency,response,rate,order,powers):
    z=np.exp(-2j*np.pi*frequency/rate)
    q=(1-z)/(1+z)/np.tan(np.pi*25/rate)
    # A common polynomial divisor leaves the transfer/model coefficients
    # unchanged while bounding the linear initializer at high-frequency anchors.
    # Without it q**6 exceeds1e17 and the initializer can land on an unstable
    # local minimum despite column scaling. Preserve that initial attempt.
    divisor=(1+q)**order
    constant=1/divisor
    den=np.column_stack([q**i/divisor for i in range(1,order+1)])
    num=np.column_stack([q**i/divisor for i in powers])
    weight=1/np.maximum(abs(response),.005)
    matrix=np.column_stack((response[:,None]*den,-num))*weight[:,None]
    target=-response*constant*weight
    real=np.vstack((matrix.real,matrix.imag));rhs=np.r_[target.real,target.imag]
    scales=np.sqrt(np.sum(real*real,axis=0));scales=np.maximum(scales,1e-300)
    coefficients,_,rank,singular=np.linalg.lstsq(real/scales,rhs,rcond=None)
    coefficients/=scales
    def predict(values):return (num@values[order:])/(constant+den@values[:order])
    def residual(values):
        delta=(predict(values)-response)*weight
        return np.r_[delta.real,delta.imag]
    result=least_squares(residual,coefficients,x_scale='jac',max_nfev=1500,
                         ftol=1e-13,xtol=1e-13,gtol=1e-13)
    values=result.x;predicted=predict(values)
    denominator=np.r_[1,values[:order]]
    numerator=np.zeros(order+1)
    numerator[powers]=values[order:]
    roots=np.roots(denominator[::-1]);digital=(1+np.tan(np.pi*25/rate)*roots)/(1-np.tan(np.pi*25/rate)*roots)
    pairs=[]
    for root,pole in zip(roots,digital):
        if root.imag<=0:continue
        a1=-2*pole.real;a2=abs(pole)**2
        pairs.append({'q_root':[float(root.real),float(root.imag)],'pole':[float(pole.real),float(pole.imag)],
                      'natural_hz_proxy':float(abs(root)*25),'a1':float(a1),'a2':float(a2),
                      'a1_float':float(np.float32(a1)),'a2_float':float(np.float32(a2)),
                      'a1_float_bits':ulp_integer(a1),'a2_float_bits':ulp_integer(a2)})
    pairs.sort(key=lambda value:value['natural_hz_proxy'])
    delta=predicted-response
    return {'denominator_q_ascending':denominator.tolist(),'numerator_q_ascending':numerator.tolist(),
            'weighted_complex_rmse':float(np.sqrt(np.mean(abs(delta*weight)**2))),
            'complex_rmse':float(np.sqrt(np.mean(abs(delta)**2))),'complex_max':float(np.max(abs(delta))),
            'stable':bool(np.all(abs(digital)<1)),'max_pole_magnitude':float(np.max(abs(digital))),
            'pairs':pairs,'denominator_roots_q':[[float(v.real),float(v.imag)] for v in roots],
            'linear_rank':int(rank),'linear_scaled_condition':float(singular[0]/singular[-1]),
            'solver_status':int(result.status),'solver_evaluations':int(result.nfev),
            'high_frequency_gain':float(numerator[-1]/denominator[-1])}


def identify():
    destination=ROOT/'identification';destination.mkdir(exist_ok=False)
    models={'hp4':(4,[4]),'general4':(4,list(range(5))),'hp_c0_6':(6,[4,5,6])}
    reports=[]
    for rate in RATES:
        index=json.loads((ROOT/f'input-{rate}/INPUTS.json').read_text());ids=np.array(index['frequency_bins'])
        frequency=ids*rate/FRAMES;fits=[];metrics=[]
        for record in index['files']:
            name=record['file'];x=wavfile.read(ROOT/f'input-{rate}'/name)[1]
            y=wavfile.read(ROOT/f'reference-{rate}/F0_C0'/name)[1]
            b=wavfile.read(ROOT/f'baseline-{rate}/F0_C0'/name)[1]
            xf=np.fft.rfft(x.astype(float),axis=0);yf=np.fft.rfft(y.astype(float),axis=0)
            channel_response=yf[ids]/xf[ids]
            pooled=np.sum(xf[ids].conj()*yf[ids],axis=1)/np.sum(abs(xf[ids])**2,axis=1)
            # Input frequencies contain deliberate tones; off-tone energy reports
            # float/noise contamination without interpreting it as a new model.
            mask=np.ones(len(yf),bool);mask[ids]=False;mask[0]=False
            leakage=float(np.sum(abs(yf[mask])**2)/np.sum(abs(yf[ids])**2))
            error=b.astype(float)-y.astype(float)
            metrics.append({'probe':name,'baseline_rmse':float(np.sqrt(np.mean(error*error))),
                            'baseline_max_abs':float(np.max(abs(error))),
                            'reference_peak':float(np.max(abs(y))),
                            'unexcited_to_excited_output_energy':leakage,
                            'stereo_transfer_rms_difference':float(np.sqrt(np.mean(abs(channel_response[:,0]-channel_response[:,1])**2)))})
            for label,response in [('pooled',pooled),('left',channel_response[:,0]),('right',channel_response[:,1])]:
                for model,(order,powers) in models.items():
                    fit=fit_model(frequency,response,rate,order,powers)
                    fits.append({'probe':name,'channel':label,'model':model,**fit})
            dump(destination/f'transfer-{rate}-{Path(name).stem}.json',{'frequencies_hz':frequency.tolist(),
                  'pooled_response':[[float(v.real),float(v.imag)] for v in pooled],
                  'left_response':[[float(v.real),float(v.imag)] for v in channel_response[:,0]],
                  'right_response':[[float(v.real),float(v.imag)] for v in channel_response[:,1]]})
        pooled4=[fit for fit in fits if fit['channel']=='pooled' and fit['model']=='hp4']
        bounded=[];eligible=all(fit['stable'] and len(fit['pairs'])==2 for fit in pooled4)
        if eligible:
            for stage in range(2):
                section={}
                for coefficient in ('a1','a2'):
                    centers=[fit['pairs'][stage][coefficient+'_float_bits'] for fit in pooled4]
                    lower=max(value-1 for value in centers);upper=min(value+1 for value in centers)
                    section[coefficient]={'centers_bits':centers,'center_span_ulps':max(centers)-min(centers),
                                          'intersection_bits':list(range(lower,upper+1)) if upper>=lower else []}
                    eligible=eligible and upper>=lower
                bounded.append(section)
        report={'sample_rate':rate,'baseline_metrics':metrics,'fits':fits,
                'stable_hp4_pooled_fits':all(fit['stable'] for fit in pooled4),
                'bounded_denominator_intersection':bounded,'eligible_for_float_search':bool(eligible)}
        dump(destination/f'results-{rate}.json',report);reports.append(report)
        print(rate,'eligible',eligible,'ULP spans',[[value[k]['center_span_ulps'] for k in ('a1','a2')] for value in bounded],flush=True)
        for fit in pooled4:print(' hp4',fit['probe'],fit['weighted_complex_rmse'],[(p['a1_float'],p['a2_float']) for p in fit['pairs']],flush=True)
    dump(destination/'SUMMARY.json',{'both_rates_eligible':all(report['eligible_for_float_search'] for report in reports),
          'rates':[{key:report[key] for key in ('sample_rate','baseline_metrics','stable_hp4_pooled_fits','bounded_denominator_intersection','eligible_for_float_search')} for report in reports]})


def diagnostics():
    destination=ROOT/'diagnostics';destination.mkdir(exist_ok=False)
    dump(destination/'DECLARATION.json',{
      'scope':'Positive-control and direct-measurement diagnostics only, using existing frozen renders. No reference rerender, model expansion, fitting-variable change or float search.',
      'positive_control':'Apply the unchanged hp4 rational-identification code to each existing frozen0.2.5 baseline multisine. Report inter-probe nearest-float pole spread; this checks whether the reference-only spread could be an inference/conditioning artifact.',
      'direct_measurements':'Compare pooled transfer across arbitrary amplitude scaling and independent phase for both reference and baseline; also compare full raw waveforms for same-phase amplitude scaling and report input float discrepancy.',
      'float_search':'Remains rejected by the original training gate; no candidate will be frozen or validated.'})
    reports=[]
    for rate in RATES:
        ids=np.array(json.loads((ROOT/f'input-{rate}/INPUTS.json').read_text())['frequency_bins'])
        frequency=ids*rate/FRAMES
        names=('phaseA_0125.wav','phaseA_0037.wav','phaseB_0125.wav')
        input_audio={name:wavfile.read(ROOT/f'input-{rate}'/name)[1] for name in names}
        transforms={name:np.fft.rfft(audio.astype(float),axis=0)[ids] for name,audio in input_audio.items()}
        label_rows=[];baseline_fits=[]
        for label in ('reference','baseline'):
            audio={name:wavfile.read(ROOT/f'{label}-{rate}/F0_C0'/name)[1] for name in names}
            responses={}
            for name in names:
                yf=np.fft.rfft(audio[name].astype(float),axis=0)[ids];xf=transforms[name]
                responses[name]=np.sum(xf.conj()*yf,axis=1)/np.sum(abs(xf)**2,axis=1)
                if label=='baseline':baseline_fits.append({'probe':name,**fit_model(frequency,responses[name],rate,4,[4])})
            differences=[]
            for a,b in [('phaseA_0125.wav','phaseA_0037.wav'),('phaseA_0125.wav','phaseB_0125.wav')]:
                delta=responses[a]-responses[b]
                differences.append({'a':a,'b':b,'complex_transfer_rmse':float(np.sqrt(np.mean(abs(delta)**2))),
                                    'complex_transfer_max':float(np.max(abs(delta))),
                                    'max_frequency_hz':float(frequency[np.argmax(abs(delta))])})
            ratio=.037/.125
            error=audio['phaseA_0037.wav'].astype(float)-ratio*audio['phaseA_0125.wav'].astype(float)
            label_rows.append({'label':label,'transfer_differences':differences,
                               'amplitude_scaling_raw_rmse':float(np.sqrt(np.mean(error*error))),
                               'amplitude_scaling_raw_max':float(np.max(abs(error)))})
        input_delta=input_audio['phaseA_0037.wav'].astype(float)-(.037/.125)*input_audio['phaseA_0125.wav'].astype(float)
        spread=[]
        for stage in range(2):
            spread.append({key:max(fit['pairs'][stage][key+'_float_bits'] for fit in baseline_fits)-min(fit['pairs'][stage][key+'_float_bits'] for fit in baseline_fits) for key in ('a1','a2')})
        report={'sample_rate':rate,'measurements':label_rows,'baseline_hp4_fits':baseline_fits,
                'baseline_hp4_nearest_float_spread_ulps':spread,
                'input_scaling_max':float(np.max(abs(input_delta))),
                'input_scaling_rmse':float(np.sqrt(np.mean(input_delta*input_delta)))}
        reports.append(report);dump(destination/f'results-{rate}.json',report)
        print(rate,'baseline ULP spread',spread,'measurements',label_rows,flush=True)
    dump(destination/'SUMMARY.json',{'rates':reports,'float_search_remains_rejected':True})


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command',choices=('generate','render-reference','render-baseline','identify','diagnostics'))
    args=parser.parse_args()
    if args.command=='generate':generate()
    elif args.command=='identify':identify()
    elif args.command=='diagnostics':diagnostics()
    else:render(args.command[7:])


if __name__=='__main__':main()
