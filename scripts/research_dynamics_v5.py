#!/usr/bin/env python3
"""New isolated step discriminators for envelope domain and float arithmetic.

Training and validation are separate commands. Models, script, source and math
header are locked before validation inputs are generated. Reference audio only;
no reference source/binary inspection, product edits, alignment or gain fitting.
"""
import argparse,ctypes,hashlib,json,subprocess,tempfile
from pathlib import Path
import numpy as np
from scipy.io import wavfile
from scipy.optimize import least_squares
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'measurements/refinement-v5-2026-12-15/dynamics'
HOST=ROOT/'build-mac/FatstackRender_artefacts/Release/FatstackRender'
REF=Path('/Library/Audio/Plug-Ins/VST3/SausageFattener.vst3')
DSP=ROOT/'plugins/Fatstack/src/Fatstack.cpp'
HEADER=DSP.parent/'FastApproxMath.h'
EXPECTED='8de1be7ed587027b1a3bdaaaf58b375cc8b8641b9a28ba2f8c24ce0529b8c056'
RATES=(44100,48000,96000)
RELEASE=.0006889700889587402
P=.9999858472729102
TRAIN_SEED=2026121521
VALIDATION_SEED=2026121522
CPP=r'''
#include "FastApproxMath.h"
#include <algorithm>
#include <cmath>
#include <cstddef>
extern "C" void predict(size_t n,const double *linear,double *out,const double *p,
 double fat,int domain,int arithmetic,double scale){
 double env=domain==2?1:0;const double threshold=std::pow(10.,-34.*fat/20.)*.99997169474612;
 const double makeup=double(fatstackMath::decibels(1.f+39.f*float(fat)))/double(fatstackMath::decibels(1.f));
 const float da=float(1-p[0]),dr=float(1-p[1]);
 constexpr double C=.9885520935058594,T=.9*C,S=.1*C;
 for(size_t i=0;i<2*n;i++){
  size_t j=i%n;double level=std::max(std::abs(linear[2*j]),std::abs(linear[2*j+1]));
  double input=level*scale;
  if(domain==1)input*=input;
  if(domain==2){double ratio=level/threshold;input=ratio<=1?1:fatstackMath::pow(float(ratio),-.9f);}
  if(domain==3)input=std::log2(std::max(level/threshold,1.));
  bool rising=domain==2?input<env:input>env;double a=rising?p[0]:p[1];float d=rising?da:dr;
  if(arithmetic==0)env+=a*(input-env);
  else if(arithmetic==1)env=(1-a)*(env-input)+input;
  else if(arithmetic==2){float e=float(env),l=float(input),af=float(a);env=e+af*(l-e);}
  else if(arithmetic==3){float e=float(env),l=float(input),af=float(a);env=std::fma(af,l-e,e);}
  else if(arithmetic==4){float e=float(env),l=float(input);env=std::fma(d,e-l,l);}
  else if(arithmetic==5){float e=float(env),l=float(input),af=1-d;env=d*e+af*l;}
  else if(arithmetic==6){double af=1-double(d);env+=af*(input-env);}
  else env+=a*(double(float(input))-env);
  double reduction;
  if(domain==2)reduction=env;
  else if(domain==3)reduction=fatstackMath::exp2(float(-.9*env));
  else{double e=domain==1?std::sqrt(std::max(env,0.))/scale:env/scale;double ratio=e/threshold;reduction=ratio<=1?1:fatstackMath::pow(float(ratio),-.9f);}
  if(i<n)continue;
  for(size_t ch=0;ch<2;ch++){
   double value=linear[2*j+ch]*makeup*reduction,a=std::abs(value);
   if(a>T)value=std::copysign(T+S*std::tanh((a-T)/S),value);
   out[2*j+ch]=value;
  }
 }
}
'''


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def dump(path,value):path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(value,indent=2,allow_nan=False)+'\n')
def invariants():
 if sha(DSP)!=EXPECTED:raise RuntimeError('Production source changed; research must remain pinned to0.2.4')
 return {'dsp':sha(DSP),'header':sha(HEADER),'host':sha(HOST),'script':sha(Path(__file__)),
         'helper':hashlib.sha256(CPP.encode()).hexdigest(),
         'reference_binary':{p.name:sha(p) for p in (REF/'Contents/MacOS').iterdir() if p.is_file()}}


def generate(phase):
 seed=TRAIN_SEED if phase=='train' else VALIDATION_SEED;fats=[.41,.67,.89] if phase=='train' else [.46,.73,.94]
 definition={'phase':phase,'seed':seed,'fatness':fats,'rates':[]}
 for rate in RATES:
  rng=np.random.default_rng(np.random.SeedSequence([seed,rate]));n=int(rate*2.7)+31;t=np.arange(n)/rate;directory=OUT/phase/f'input-{rate}';directory.mkdir(parents=True)
  if phase=='train':
   levels=np.array([.001,.17,.025,.22,.065,.012,.19,.033,.001]);amplitude=levels[np.minimum((t/.3).astype(int),8)]
   loud=amplitude*np.where(np.arange(n)%2,-1.,1.)
   quiet=.00024*np.sin(2*np.pi*1723*t+rng.uniform(-np.pi,np.pi))
   probes={'isolated_plateau_steps':(np.column_stack((loud,quiet)),1)}
  else:
   # Independent amplitudes/durations and channel direction; start/end stay quiet.
   times=np.r_[0.,.31,np.cumsum(rng.uniform(.16,.29,9))+.31];times=times[times<2.35];times=np.r_[times,2.35]
   levels=rng.choice([.014,.031,.049,.083,.137,.207,.229],len(times));levels[0]=.001;levels[-1]=.001
   indices=np.minimum(np.searchsorted(times,t,side='right')-1,len(levels)-1)
   loud=levels[indices]*np.where(np.arange(n)%2,-1.,1.)
   quiet=.00029*np.sin(2*np.pi*2377*t+rng.uniform(-np.pi,np.pi))
   left=np.column_stack((loud,quiet))
   # Signed isolated bursts on the opposite channel, with nonzero release floors.
   amplitude=np.full(n,.001)
   for onset in [.34,.71,1.19,1.66,2.03]:
    duration=rng.uniform(.035,.095);mask=(t>=onset)&(t<onset+duration);amplitude[mask]=rng.uniform(.12,.23)
   right_loud=amplitude*np.where(np.arange(n)%2,1.,-1.)
   right_quiet=.00027*np.sin(2*np.pi*3011*t+rng.uniform(-np.pi,np.pi))
   probes={'left_random_plateaus':(left,1),'right_isolated_bursts':(np.column_stack((right_quiet,right_loud)),0)}
  metadata=[]
  for name,(audio,q) in probes.items():
   path=directory/f'{name}.wav';wavfile.write(path,rate,audio.astype(np.float32));metadata.append({'name':name,'quiet_channel':q,'frames':n,'sha256':sha(path)})
  plan={'cases':[{'name':f'F{int(round(f*100))}','parameters':{'0':f,'1':0.,'2':.5}} for f in [0.,*fats]]};p=OUT/phase/f'plan-{rate}.json';dump(p,plan)
  definition['rates'].append({'rate':rate,'probes':metadata,'plan_sha256':sha(p)})
 dump(OUT/phase/'definition.json',definition);return definition


def render(phase,definition):
 for entry in definition['rates']:
  rate=entry['rate'];destination=OUT/phase/f'reference-{rate}';directory=OUT/phase/f'input-{rate}'
  command=[str(HOST),'--plugin',str(REF),'--input',str(directory),'--output',str(destination),'--plan',str(OUT/phase/f'plan-{rate}.json'),'--sample-rate',str(rate),'--block-size','128','--warmup-cycles','1']
  result=subprocess.run(command,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True);(OUT/phase/f'render-{rate}.log').write_text(result.stdout)
  if result.returncode:raise RuntimeError(result.stdout)


def datasets(phase,definition):
 rows=[]
 for entry in definition['rates']:
  rate=entry['rate']
  for probe in entry['probes']:
   name=probe['name'];q=probe['quiet_channel'];ref=OUT/phase/f'reference-{rate}'
   base=wavfile.read(ref/f'F0/{name}.wav')[1].astype(float)
   if np.max(abs(base))>.88:raise ValueError('F0 clipped/near-limiter detector control; stop rather than fit it')
   for fat in definition['fatness']:
    target=wavfile.read(ref/f'F{int(round(fat*100))}/{name}.wav')[1].astype(float)
    if np.max(abs(target[:,q]))>.7:raise ValueError('Quiet measurement channel enters limiter')
    rows.append({'rate':rate,'probe':name,'fatness':fat,'quiet_channel':q,'base':np.ascontiguousarray(base),'target':target})
 return rows


class Model:
 def __enter__(self):
  self.temp=tempfile.TemporaryDirectory(prefix='dynamicsv5-');p=Path(self.temp.name);source=p/'model.cpp';source.write_text(CPP);library=p/'libmodel.dylib'
  subprocess.run(['clang++','-std=c++17','-O3','-ffp-contract=off','-fno-fast-math','-shared','-dynamiclib','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I',str(HEADER.parent),str(source),'-o',str(library)],check=True)
  self.library=ctypes.CDLL(str(library));self.api=self.library.predict;array=np.ctypeslib.ndpointer(dtype=np.float64,flags='C_CONTIGUOUS');self.api.argtypes=[ctypes.c_size_t,array,array,array,ctypes.c_double,ctypes.c_int,ctypes.c_int,ctypes.c_double];return self
 def __exit__(self,*args):self.temp.cleanup()
 def predict(self,row,model):
  z=np.empty_like(row['base']);p=np.asarray([model['attack'],model['release']],dtype=np.float64);self.api(len(z),row['base'],z,p,row['fatness'],model['domain'],model['arithmetic'],model['scale']);return z


def metrics(z,y):
 d=z-y;rms=float(np.sqrt(np.mean(d*d)));reference=float(np.sqrt(np.mean(y*y)));maximum=float(np.max(abs(d)))
 return {'max_abs_error':maximum,'rmse':rms,'relative_rms_error_db':float(20*np.log10(max(rms,1e-20)/max(reference,1e-20))),
         'passes_1e_minus6':maximum<=1e-6,'samples_over_1e_minus6':int(np.count_nonzero(abs(d)>1e-6))}


def evaluate(api,data,models):
 rows=[]
 for model in models:
  for row in data:
   z=api.predict(row,model);q=row['quiet_channel'];rows.append({'model':model['name'],'rate':row['rate'],'probe':row['probe'],'fatness':row['fatness'],
      'raw_complete_quiet_channel':metrics(z[:,q],row['target'][:,q]),'raw_complete_stereo':metrics(z,row['target'])})
 return rows


def summarize(rows):
 result=[]
 for name in sorted({r['model'] for r in rows}):
  rr=[r for r in rows if r['model']==name]
  result.append({'model':name,'cases':len(rr),'mean_quiet_rmse':float(np.mean([r['raw_complete_quiet_channel']['rmse'] for r in rr])),
   'max_quiet_error':max(r['raw_complete_quiet_channel']['max_abs_error'] for r in rr),
   'mean_stereo_rmse':float(np.mean([r['raw_complete_stereo']['rmse'] for r in rr])),
   'max_stereo_error':max(r['raw_complete_stereo']['max_abs_error'] for r in rr),
   'quiet_passes':sum(r['raw_complete_quiet_channel']['passes_1e_minus6'] for r in rr),
   'stereo_passes':sum(r['raw_complete_stereo']['passes_1e_minus6'] for r in rr)})
 return sorted(result,key=lambda r:r['mean_quiet_rmse'])


def train():
 if (OUT/'model-lock.json').exists():raise FileExistsError('Model already locked; no fitting after selection')
 before=invariants();definition=generate('train');render('train',definition);data=datasets('train',definition);training=[r for r in data if r['rate']==96000]
 models=[]
 with Model() as api:
  def fit(model,fit_release):
   initial=np.array([model['attack'],model['release']]) if fit_release else np.array([model['attack']])
   def residual(x):
    trial={**model,'attack':float(x[0]),'release':float(x[1]) if fit_release else RELEASE};pieces=[]
    for row in training:
     q=row['quiet_channel'];d=(api.predict(row,trial)[:,q]-row['target'][:,q])[::8];norm=np.sqrt(np.mean(row['target'][:,q]**2));pieces.append(d/(max(norm,.00001)*np.sqrt(len(d))))
    return np.concatenate(pieces)
   bounds=([.0001,.00001],[.08,.02]) if fit_release else ([.0078],[.009])
   f=least_squares(residual,initial,bounds=bounds,x_scale='jac',diff_step=5e-4,max_nfev=45,ftol=1e-12,xtol=1e-12,gtol=1e-12)
   return {**model,'attack':float(f.x[0]),'release':float(f.x[1]) if fit_release else RELEASE,'fit_cost':float(f.cost),'fit_evaluations':int(f.nfev)}
  for domain,label in [(0,'peak'),(1,'squared_power'),(2,'linear_gain'),(3,'log_gain')]:
   model={'name':f'domain_{label}','domain':domain,'arithmetic':0,'scale':1.,'attack':.00839442,'release':RELEASE}
   models.append(fit(model,True))
  for arithmetic in range(8):
   for scale_label,scale in ([('F0',1.)] if arithmetic in [0,1,6] else [('F0',1.),('pre_P',1/P),('pre_makeup',1/(P*1.1219635009765625))]):
    model={'name':f'peak_arithmetic{arithmetic}_{scale_label}','domain':0,'arithmetic':arithmetic,'scale':scale,'attack':.00839442,'release':RELEASE}
    models.append(fit(model,False))
  baseline={'name':'production_v024','domain':0,'arithmetic':0,'scale':1.,'attack':.00839442,'release':RELEASE};models.append(baseline)
  rows=evaluate(api,data,models);summary=summarize(rows)
 after=invariants()
 if after!=before:raise RuntimeError('Pinned source/header/script/host/reference changed during training')
 eligible={m['name']:m for m in models if m['name'].startswith('peak_arithmetic')}
 selected=next(r['model'] for r in summary if r['model'] in eligible)
 lock={'selected':selected,'models':models,'invariants':before,'training_seed':TRAIN_SEED,'validation_seed':VALIDATION_SEED,
       'selection':'Arithmetic candidate chosen by raw complete quiet-channel mean RMS on training probes only. Domain comparisons are discrimination controls. Release andP² stayfixed for candidate selection.',
       'training_definition_sha256':sha(OUT/'train/definition.json'),'training_plan_hashes':{str(p.relative_to(OUT)):sha(p) for p in (OUT/'train').glob('plan-*.json')}}
 dump(OUT/'training-results.json',{'summary':summary,'rows':rows});dump(OUT/'model-lock.json',lock)
 print(json.dumps({'selected':selected,'summary':summary,'domain_parameters':[m for m in models if m['name'].startswith('domain_')]},indent=2))


def validate():
 lock=json.loads((OUT/'model-lock.json').read_text())
 if lock['invariants']!=invariants():raise RuntimeError('Model/script/source changed after selection; refusing validation')
 if (OUT/'validation-results.json').exists():raise FileExistsError('Independent validation already frozen')
 definition=generate('validation');before=invariants();inputs={str(p.relative_to(OUT)):sha(p) for p in (OUT/'validation').rglob('*') if p.is_file()};dump(OUT/'validation-frozen-before.json',{'invariants':before,'model_lock_sha256':sha(OUT/'model-lock.json'),'inputs_plans':inputs})
 render('validation',definition);data=datasets('validation',definition)
 with Model() as api:rows=evaluate(api,data,lock['models'])
 after=invariants()
 if before!=after:raise RuntimeError('Source/helper/host/reference changed during validation')
 for name,wanted in inputs.items():
  if sha(OUT/name)!=wanted:raise RuntimeError('Validation inputs/plans changed')
 summary=summarize(rows);baseline={(r['rate'],r['probe'],r['fatness']):r for r in rows if r['model']=='production_v024'};comparison=[]
 for row in [r for r in rows if r['model']==lock['selected']]:
  old=baseline[row['rate'],row['probe'],row['fatness']];comparison.append({'rate':row['rate'],'probe':row['probe'],'fatness':row['fatness'],
   'quiet_rms_before':old['raw_complete_quiet_channel']['rmse'],'quiet_rms_after':row['raw_complete_quiet_channel']['rmse'],
   'stereo_max_before':old['raw_complete_stereo']['max_abs_error'],'stereo_max_after':row['raw_complete_stereo']['max_abs_error'],
   'quiet_rms_regressed':row['raw_complete_quiet_channel']['rmse']>old['raw_complete_quiet_channel']['rmse'],
   'stereo_max_regressed':row['raw_complete_stereo']['max_abs_error']>old['raw_complete_stereo']['max_abs_error']})
 outputs={str(p.relative_to(OUT)):sha(p) for p in (OUT/'validation').rglob('*.wav') if 'reference-' in str(p)}
 dump(OUT/'validation-results.json',{'scope':'Isolated reference-derived filter input, raw complete quiet channel and stereo; no alignment/gainfit. This is not a complete candidate/plugin certificate.',
  'selected':lock['selected'],'summary':summary,'comparison':comparison,'rows':rows,'invariants_after':after,'output_hashes':outputs})
 print(json.dumps({'selected':lock['selected'],'summary':summary,'comparison':comparison},indent=2))


def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('command',choices=['train','validate']);a=p.parse_args()
 OUT.mkdir(parents=True,exist_ok=True)
 if a.command=='train':train()
 else:validate()

if __name__=='__main__':main()
