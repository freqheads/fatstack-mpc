#!/usr/bin/env python3
"""Causal limiter-normalization and warmed envelope validation.

Uses independently generated stereo keys and black-box reference renders only.
No frozen unseen-v023 data, model edits, alignment, or output level fits are used.
"""
import ctypes,hashlib,json,subprocess,tempfile
from pathlib import Path
import numpy as np
from scipy.io import wavfile
from scipy.optimize import least_squares
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'measurements/refinement-v4-2026-12-15/dynamics'
OLD=ROOT/'measurements/sample-accuracy-2026-12-15/dynamics-v3'
HOST=ROOT/'build-mac/FatstackRender_artefacts/Release/FatstackRender'
REF=Path('/Library/Audio/Plug-Ins/VST3/SausageFattener.vst3')
RATES=(44100,48000,96000)
FATS=(.25,.5,.75,1.)
CPP=r'''
#include "FastApproxMath.h"
#include <algorithm>
#include <cmath>
#include <cstddef>
extern "C" double normalization(){return double(fatstackMath::decibels(.1f))*double(fatstackMath::decibels(-.1f));}
extern "C" void predict(size_t n,const double *measure,const double *detector,double *out,const double *p,double fat){
 double env=0,threshold=p[2]*std::pow(10.,-34.*fat/20.);
 double makeup=double(fatstackMath::decibels(1.f+39.f*float(fat)))/double(fatstackMath::decibels(1.f));
 for(size_t i=0;i<2*n;i++){
  size_t j=i%n;double level=detector[j];env+=(level>env?p[0]:p[1])*(level-env);
  if(i<n)continue;
  double ratio=env/threshold;out[j]=measure[j]*makeup*(ratio<=1?1:fatstackMath::pow(float(ratio),-.9f));
 }
}
'''

def write_json(path,value):path.write_text(json.dumps(value,indent=2,allow_nan=False)+'\n')
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def generate():
 OUT.mkdir(parents=True,exist_ok=True)
 for rate in RATES:
  folder=OUT/f'input-{rate}';folder.mkdir(exist_ok=True)
  source=wavfile.read(OLD/f'input-{rate}/train_ladder.wav')[1]
  for name,factor in [('low_ladder',.25),('high_ladder',4.)]:
   path=folder/f'{name}.wav'
   if not path.exists():
    audio=source.copy();audio[:,0]*=factor;wavfile.write(path,rate,audio)
  path=folder/'heldout_stereo_keys.wav'
  if not path.exists():wavfile.write(path,rate,wavfile.read(OLD/f'input-{rate}/heldout_swapped.wav')[1]*np.float32(4.))
 plan=OUT/'plan.json';write_json(plan,{'cases':[{'name':f'F{f}','parameters':{'0':f/100,'1':0.,'2':.5}} for f in (0,25,50,75,100)]})
 for rate in RATES:
  dest=OUT/f'reference-{rate}'
  if not dest.exists():subprocess.run([str(HOST),'--plugin',str(REF),'--input',str(OUT/f'input-{rate}'),'--output',str(dest),'--plan',str(plan),'--sample-rate',str(rate),'--warmup-cycles','1'],check=True)
  safe=OUT/f'safe-input-{rate}';safe.mkdir(exist_ok=True);safe_path=safe/'heldout_stereo_keys_safe.wav'
  if not safe_path.exists():wavfile.write(safe_path,rate,wavfile.read(OLD/f'input-{rate}/heldout_swapped.wav')[1]*np.float32(2.))
  safe_dest=OUT/f'safe-reference-{rate}'
  if not safe_dest.exists():subprocess.run([str(HOST),'--plugin',str(REF),'--input',str(safe),'--output',str(safe_dest),'--plan',str(plan),'--sample-rate',str(rate),'--warmup-cycles','1'],check=True)

def datasets():
 rows=[]
 for rate in RATES:
  for name in ['high_ladder','low_ladder','heldout_stereo_keys_safe']:
   refdir=OUT/(f'safe-reference-{rate}' if name.endswith('_safe') else f'reference-{rate}')
   base=wavfile.read(refdir/f'F0/{name}.wav')[1].astype(float)
   # Recover the known C0 limiter only where its inverse is well-conditioned.
   # The retained original 4x-key control saturated and is excluded, not inverted.
   C=.9885520935058594;T=.9*C;S=.1*C;mag=abs(base)
   if np.max(mag)>C-.005:raise ValueError(f'F0 detector-control inversion would be ill-conditioned: {rate}/{name}')
   base=np.where(mag>T,np.sign(base)*(T+S*np.arctanh(np.clip((mag-T)/S,0,1-1e-12))),base)
   quiet=np.ones(len(base),int)
   if name=='heldout_stereo_keys_safe':quiet[len(base)//2:]=0
   measurement=np.ascontiguousarray(base[np.arange(len(base)),quiet]);detector=np.ascontiguousarray(np.max(abs(base),axis=1))
   for fat in FATS:
    y=wavfile.read(refdir/f'F{int(fat*100)}/{name}.wav')[1].astype(float);target=np.ascontiguousarray(y[np.arange(len(base)),quiet]);mask=(abs(measurement)<.004)&(abs(target)<.7)
    rows.append({'rate':rate,'probe':name,'fatness':fat,'measure':measurement,'detector':detector,'target':target,'mask':mask})
 return rows

def metrics(z,row):
 d=(z-row['target'])[row['mask']];y=row['target'][row['mask']]
 return {'max_abs_error':float(np.max(abs(d))),'rmse':float(np.sqrt(np.mean(d*d))),
         'relative_error_db':float(20*np.log10(max(np.linalg.norm(d),1e-20)/max(np.linalg.norm(y),1e-20)))}

def main():
 generate();data=datasets();p0=np.array([.00839442,.000688977,1.]);fitted_v3=np.array([.008394291624571972,.0006889700852827647,.9999715148659677])
 header=ROOT/'plugins/Fatstack/src/FastApproxMath.h'
 with tempfile.TemporaryDirectory(prefix='fatstack-dynv4-') as td:
  td=Path(td);source=td/'dyn.cpp';source.write_text(CPP);libpath=td/'libdyn.dylib'
  subprocess.run(['clang++','-std=c++17','-O3','-ffp-contract=off','-fno-fast-math','-shared','-dynamiclib','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I',str(header.parent),str(source),'-o',str(libpath)],check=True)
  lib=ctypes.CDLL(str(libpath));lib.normalization.restype=ctypes.c_double;P=lib.normalization();api=lib.predict;array=np.ctypeslib.ndpointer(dtype=np.float64,flags='C_CONTIGUOUS');api.argtypes=[ctypes.c_size_t,array,array,array,array,ctypes.c_double]
  def predict(row,p):
   z=np.empty(len(row['target']));api(len(z),row['measure'],row['detector'],z,np.ascontiguousarray(p),row['fatness']);return z
  def evaluate(label,p,collection=data):
   return [{'model':label,'rate':row['rate'],'probe':row['probe'],'fatness':row['fatness'],**metrics(predict(row,p),row)} for row in collection]
  # Exact public P powers are selected hypotheses, not output gain calibration.
  all_rows=[]
  for power in [0,1,2,3]:
   for timing,coeff in [('production',p0),('v3',fitted_v3)]:
    p=np.array([coeff[0],coeff[1],P**power]);all_rows+=evaluate(f'{timing}_P{power}',p)
  all_rows+=evaluate('v3_free_threshold',fitted_v3)
  # Fixed P^2: fit attack/release only to one96k high-amplitude ladder acrossFatness.
  training=[r for r in data if r['rate']==96000 and r['probe']=='high_ladder']
  def residual(coeff,collection,factor):
   p=np.array([coeff[0],coeff[1],factor]);parts=[]
   for row in collection:
    mask=row['mask'].copy();mask[np.arange(len(mask))%16!=0]=False
    parts.append((predict(row,p)-row['target'])[mask]/(.001*np.sqrt(np.sum(mask))))
   return np.concatenate(parts)
  fit=least_squares(lambda x:residual(x,training,P*P),fitted_v3[:2],diff_step=1e-3,x_scale='jac',ftol=1e-12,xtol=1e-12,gtol=1e-12,max_nfev=35)
  pfit=np.r_[fit.x,P*P];all_rows+=evaluate('P2_timing_fit96k_high',pfit)
  # Stability fits diagnose rate/Fatness effects; their outputs are never used for validation.
  stability=[]
  for rate in RATES:
   for fat in FATS:
    collection=[r for r in data if r['rate']==rate and r['fatness']==fat and r['probe']=='high_ladder']
    local=least_squares(lambda x:residual(x,collection,P*P),pfit[:2],diff_step=1e-3,x_scale='jac',ftol=1e-12,xtol=1e-12,gtol=1e-12,max_nfev=30)
    stability.append({'rate':rate,'fatness':fat,'probe':'high_ladder','attack':float(local.x[0]),'release':float(local.x[1]),'cost':float(local.cost)})
  for rate in RATES:
   collection=[r for r in data if r['rate']==rate and r['fatness']==1. and r['probe']=='low_ladder']
   local=least_squares(lambda x:residual(x,collection,P*P),pfit[:2],diff_step=1e-3,x_scale='jac',ftol=1e-12,xtol=1e-12,gtol=1e-12,max_nfev=30)
   stability.append({'rate':rate,'fatness':1.,'probe':'low_ladder','attack':float(local.x[0]),'release':float(local.x[1]),'cost':float(local.cost)})
  # Nearest float decays test a concrete coefficient representation without refitting.
  pa=1.-float(np.float32(1.-fit.x[0]));pr=1.-float(np.float32(1.-fit.x[1]));all_rows+=evaluate('P2_nearest_float_decay',np.array([pa,pr,P*P]))
  exact_release=1.-float(np.float32(np.exp(-1./(.0329*44100))))
  attack_double=1.-np.exp(-1./(.00269*44100))
  attack_float_decay=1.-float(np.float32(1.-attack_double))
  all_rows+=evaluate('P2_production_attack_release32.9_float_decay',np.array([p0[0],exact_release,P*P]))
  all_rows+=evaluate('P2_attack2.69_double_release32.9_float_decay',np.array([attack_double,exact_release,P*P]))
  all_rows+=evaluate('P2_attack2.69_float_decay_release32.9_float_decay',np.array([attack_float_decay,exact_release,P*P]))
  summaries=[]
  for label in sorted({r['model'] for r in all_rows}):
   rr=[r for r in all_rows if r['model']==label and not(r['rate']==96000 and r['probe']=='high_ladder')]
   summaries.append({'model':label,'heldout_cases':len(rr),'max_abs_error':max(r['max_abs_error'] for r in rr),'mean_rmse':float(np.mean([r['rmse'] for r in rr])),
                     'median_relative_error_db':float(np.median([r['relative_error_db'] for r in rr]))})
  report={'normalization_P':P,'P_squared':P*P,'training':'96k high_ladder only; heldout rates/amplitudes/stereo keys unchanged','control_exclusion':'Initial heldout_stereo_keys F0 saturated; kept as invalid detector-control diagnostics and replaced in valid comparisons with independently rendered half-level _safe key. Known C0 soft limiter is inverted for safe F0 baseline peaks with a .005FS distance from ceiling; no saturation inversion is attempted.',
          'fitted_parameters':pfit.tolist(),'nearest_float_decay_parameters':[pa,pr,P*P],'nominal_time_candidates':{'release32.9_float_decay':exact_release,'attack2.69_double':float(attack_double),'attack2.69_float_decay':attack_float_decay},'summary':summaries,'stability':stability,'rows':all_rows,
          'source_sha256':hashlib.sha256(CPP.encode()).hexdigest(),'header_sha256':sha(header),'inputs':{str(p.relative_to(OUT)):sha(p) for pattern in ('input-*/*.wav','safe-input-*/*.wav') for p in OUT.glob(pattern)}}
  write_json(OUT/'validation.json',report);print(json.dumps({'P':P,'parameters':pfit.tolist(),'summary':summaries,'stability':stability},indent=2))

if __name__=='__main__':main()
