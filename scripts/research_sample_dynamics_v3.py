#!/usr/bin/env python3
"""Warmed stereo-key measurements that isolate linked envelope arithmetic.

Reference-only audio renders, generated stimuli, and the public fastapprox helper
are used. Quiet-channel output avoids the final limiter, while measured F0 audio
provides the exact filtered detector path. No proprietary binary inspection.
"""
import ctypes,hashlib,json,subprocess,tempfile
from pathlib import Path
import numpy as np
from scipy.io import wavfile
from scipy.optimize import least_squares
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'measurements/sample-accuracy-2026-12-15/dynamics-v3'
HOST=ROOT/'build-mac/FatstackRender_artefacts/Release/FatstackRender'
REF=Path('/Library/Audio/Plug-Ins/VST3/SausageFattener.vst3')
RATES=(44100,48000,96000)
CPP=r'''
#include "FastApproxMath.h"
#include <algorithm>
#include <cmath>
#include <cstddef>
extern "C" void predict(size_t n,const double *measure,const double *detector,double *out,
 const double *p,double fat,int stateMode,int coeffMode,double stateScale){
 const float da=float(1-p[0]),dr=float(1-p[1]);
 const float aa=coeffMode==1?1.f-da:float(p[0]),ar=coeffMode==1?1.f-dr:float(p[1]);
 double env=0;
 const double threshold=p[2]*std::pow(10.,-34.*fat/20.);
 const double makeup=double(fatstackMath::decibels(1.f+39.f*float(fat)))/double(fatstackMath::decibels(1.f));
 for(size_t i=0;i<n*2;i++){
  size_t j=i%n;double level=detector[j]*stateScale;
  bool rising=level>env;float a=rising?aa:ar,d=rising?da:dr;float e=float(env),l=float(level);
  if(stateMode==0)env+=(rising?p[0]:p[1])*(level-env);
  if(stateMode==1)env=e+a*(l-e);
  if(stateMode==2)env=d*(e-l)+l;
  if(stateMode==3)env=std::fma(a,l-e,e);
  if(stateMode==4)env=std::fma(d,e-l,l);
  if(stateMode==5)env=d*e+a*l;
  if(stateMode==6)env=std::fma(d,e,a*l);
  if(i<n)continue;
  double ratio=(env/stateScale)/threshold;
  double reduction=ratio<=1?1:fatstackMath::pow(float(ratio),-.9f);
  out[j]=measure[j]*makeup*reduction;
 }
}
'''

def generate():
 OUT.mkdir(parents=True,exist_ok=True)
 for rate in RATES:
  folder=OUT/f'input-{rate}';folder.mkdir(exist_ok=True);n=rate*3+17;t=np.arange(n)/rate
  amp=np.array([.0003,.004,.015,.05,.16,.01,.07,.001])[np.minimum((t/.375).astype(int),7)]
  ladder=np.column_stack((amp*np.sin(2*np.pi*997*t),.00035*np.sin(2*np.pi*2333*t+.7)))
  rng=np.random.default_rng(2026121507);key=rng.choice([-.17,-.07,-.02,-.004,.004,.02,.07,.17],n//1021+1)[np.arange(n)//1021]
  telegraph=np.column_stack((key,.0004*np.sin(2*np.pi*3251*t+.31)))
  swap=telegraph.copy();swap[n//2:]=swap[n//2:,::-1]
  for name,audio in [('train_ladder',ladder),('heldout_telegraph',telegraph),('heldout_swapped',swap)]:
   path=folder/f'{name}.wav'
   if not path.exists():wavfile.write(path,rate,audio.astype(np.float32))
 plan=OUT/'plan.json';plan.write_text(json.dumps({'cases':[{'name':f'F{f}','parameters':{'0':f/100,'1':0.,'2':.5}} for f in (0,50,100)]},indent=2)+'\n')
 for rate in RATES:
  destination=OUT/f'reference-{rate}'
  if not destination.exists():subprocess.run([str(HOST),'--plugin',str(REF),'--input',str(OUT/f'input-{rate}'),'--output',str(destination),'--plan',str(plan),'--sample-rate',str(rate),'--warmup-cycles','1'],check=True)

def datasets():
 result=[]
 for rate in RATES:
  for name in ['train_ladder','heldout_telegraph','heldout_swapped']:
   base=wavfile.read(OUT/f'reference-{rate}/F0/{name}.wav')[1].astype(float)
   detector=np.ascontiguousarray(np.max(abs(base),axis=1));quiet=np.ones(len(base),dtype=int)
   if name=='heldout_swapped':quiet[len(base)//2:]=0
   measure=np.ascontiguousarray(base[np.arange(len(base)),quiet])
   for fat in [.5,1.]:
    target=wavfile.read(OUT/f'reference-{rate}/F{int(fat*100)}/{name}.wav')[1].astype(float)
    y=np.ascontiguousarray(target[np.arange(len(base)),quiet]);mask=(abs(measure)<.002)&(abs(y)<.5)
    result.append((rate,name,fat,measure,detector,y,mask))
 return result

def metrics(z,y,mask):
 d=(z-y)[mask];yy=y[mask]
 return {'max_abs_error':float(np.max(abs(d))),'rmse':float(np.sqrt(np.mean(d*d))),
         'relative_error_db':float(20*np.log10(max(np.linalg.norm(d),1e-20)/max(np.linalg.norm(yy),1e-20)))}

def main():
 generate();data=datasets();reports=[]
 with tempfile.TemporaryDirectory(prefix='fatstack-dynamicsv3-') as temp:
  temp=Path(temp);source=temp/'dyn.cpp';source.write_text(CPP);library=temp/'libdyn.dylib';header=ROOT/'plugins/Fatstack/src/FastApproxMath.h'
  subprocess.run(['clang++','-std=c++17','-O3','-ffp-contract=off','-fno-fast-math','-shared','-dynamiclib','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I',str(header.parent),str(source),'-o',str(library)],check=True)
  api=ctypes.CDLL(str(library)).predict;arr=np.ctypeslib.ndpointer(dtype=np.float64,flags='C_CONTIGUOUS');api.argtypes=[ctypes.c_size_t,arr,arr,arr,arr,ctypes.c_double,ctypes.c_int,ctypes.c_int,ctypes.c_double]
  def predict(row,p,sm,cm,scale):
   rate,name,fat,measure,det,y,mask=row;out=np.empty(len(y));api(len(y),measure,det,out,np.ascontiguousarray(p),fat,sm,cm,scale);return out
  p0=np.array([.00839442,.000688977,1.])
  # Train only on 96k ladder, evaluate every other signal/rate unchanged.
  train=[r for r in data if r[0]==96000 and r[1]=='train_ladder']
  for sm in range(7):
   for cm in ((0,) if sm==0 else (0,1)):
    for scale in ((1.,) if sm==0 else (1.,1/1.1219635009765625)):
     def residual(p):
      parts=[]
      for row in train:
       z=predict(row,p,sm,cm,scale);mask=row[-1].copy();mask[1::8]=False;mask[2::8]=False;mask[3::8]=False;mask[4::8]=False;mask[5::8]=False;mask[6::8]=False;mask[7::8]=False
       parts.append((z-row[-2])[mask]/(.001*np.sqrt(np.sum(mask))))
      return np.concatenate(parts)
     fit=least_squares(residual,p0,x_scale='jac',diff_step=3e-4,max_nfev=35,ftol=1e-11,xtol=1e-11,gtol=1e-11,bounds=([.0082,.00067,.998],[.0086,.00071,1.002]))
     rows=[]
     for row in data:
      z=predict(row,fit.x,sm,cm,scale);rows.append({'rate':row[0],'probe':row[1],'fatness':row[2],**metrics(z,row[-2],row[-1])})
     report={'state_mode':sm,'coefficient_mode':cm,'state_scale':scale,'parameters':fit.x.tolist(),'cost':float(fit.cost),'nfev':int(fit.nfev),'rows':rows}
     reports.append(report);(OUT/'state-arithmetic-fits.json').write_text(json.dumps({'scope':'Fit96k train_ladder only; other probes/rates held out. Quiet channel, measured F0 detector.','reports':reports},indent=2)+'\n')
     held=[r['rmse'] for r in rows if not(r['rate']==96000 and r['probe']=='train_ladder')]
     print(sm,cm,scale,fit.x,'held meanRMS',np.mean(held),'maxRMS',max(held),flush=True)
  # Preserve an unfitted production comparator on exactly the same datasets.
  rows=[]
  for row in data:
   z=predict(row,p0,0,0,1.);rows.append({'rate':row[0],'probe':row[1],'fatness':row[2],**metrics(z,row[-2],row[-1])})
  (OUT/'production-envelope-comparator.json').write_text(json.dumps({'parameters':p0.tolist(),'rows':rows},indent=2)+'\n')

if __name__=='__main__':main()
