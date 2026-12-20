#!/usr/bin/env python3
"""Native checks of frozen stage-gate prototypes; no product edits or fitting.

Reusable APIs: compile_models(sources, build_directory), then
render_audio(renderer, audio, rate, block, normalized_parameters, events=[]).
The event bridge restarts host blocks after each event exactly as OfflineRender.
"""
import argparse,ctypes,hashlib,json,subprocess,tempfile
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from scipy.io import wavfile
from render_candidate_matrix import input_directory
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'measurements/refinement-v5-2026-12-15/idle-gate-regression'
TRIAL=ROOT/'measurements/refinement-v5-2026-12-15/idle/gate-trial'
EXPECTED='8de1be7ed587027b1a3bdaaaf58b375cc8b8641b9a28ba2f8c24ce0529b8c056'
SOURCES={'baseline':TRIAL/'baseline.cpp','keep':TRIAL/'gate_reset0.cpp','reset':TRIAL/'gate_reset1.cpp'}
BRIDGE=r'''
#include "mpc_plugin.h"
#undef MPC_PLUGIN_ENTRY
#define MPC_PLUGIN_ENTRY(PluginClass)
#include "model.cpp"
#include <vector>
static void setNormalized(Fatstack& dsp,const float* values){
 for(int k=0;k<4;k++)dsp.set(k,dsp.param(k).toPlain(values[k]));
}
extern "C" __attribute__((visibility("default"))) void render_schedule(
 int count,const float* input,float* output,const float* initial,int eventCount,
 const int* eventFrames,const float* eventValues,int block,double rate){
 mpc::ScopedDenormalsOff denormals;
 Fatstack dsp;setNormalized(dsp,initial);dsp.prepare(rate,block);dsp.reset();
 std::vector<float> left(count),right(count),outLeft(count),outRight(count);
 for(int i=0;i<count;i++){left[i]=input[i*2];right[i]=input[i*2+1];}
 int offset=0,event=0;
 while(offset<count){
  while(event<eventCount && eventFrames[event]==offset){setNormalized(dsp,eventValues+event*4);++event;}
  int end=offset+std::min(block,count-offset);
  if(event<eventCount)end=std::min(end,eventFrames[event]);
  if(end<=offset)return;
  const float* in[]={left.data()+offset,right.data()+offset};float* out[]={outLeft.data()+offset,outRight.data()+offset};
  mpc::ProcessContext context;context.inputs=in;context.outputs=out;context.numInputs=context.numOutputs=2;
  context.numFrames=end-offset;context.sampleRate=rate;dsp.process(context);offset=end;
 }
 for(int i=0;i<count;i++){output[i*2]=outLeft[i];output[i*2+1]=outRight[i];}
}
'''


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def dump(path,x):path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(x,indent=2,allow_nan=False)+'\n')


class NativeRenderer:
 def __init__(self,library):
  self.library=ctypes.CDLL(str(library));self.api=self.library.render_schedule
  floats=np.ctypeslib.ndpointer(dtype=np.float32,flags='C_CONTIGUOUS');ints=np.ctypeslib.ndpointer(dtype=np.int32,flags='C_CONTIGUOUS')
  self.api.argtypes=[ctypes.c_int,floats,floats,floats,ctypes.c_int,ints,floats,ctypes.c_int,ctypes.c_double]
  self.api.restype=None


def compile_models(sources,build_directory):
 """Compile unchanged own prototype source snapshots; returns reusable renderers."""
 root=Path(build_directory);root.mkdir(parents=True,exist_ok=True);renderers={}
 for label,path in sources.items():
  build=root/label;build.mkdir();(build/'model.cpp').write_bytes(Path(path).read_bytes());(build/'bridge.cpp').write_text(BRIDGE)
  (build/'FastApproxMath.h').write_bytes((ROOT/'plugins/Fatstack/src/FastApproxMath.h').read_bytes());library=build/'render.dylib'
  subprocess.run(['clang++','-std=c++17','-O3','-fvisibility=hidden','-shared','-dynamiclib','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(ROOT.parent/'mpc-plugin-builder-sdk/framework'),str(build/'bridge.cpp'),'-o',str(library)],check=True)
  renderers[label]=NativeRenderer(library)
 return renderers


def normalized_array(mapping,previous=None):
 values=np.array([.8,0.,0.,.5],np.float32) if previous is None else previous.copy();names=['Output','Fatness','Color','Gain']
 for name,value in mapping.items():
  if name not in names:raise ValueError(f'Unknown parameter{name}')
  if not np.isfinite(value) or value<0 or value>1:raise ValueError(f'Invalid normalized parameter{name}')
  values[names.index(name)]=np.float32(value)
 return values


def render_audio(renderer,audio,rate,block,normalized_parameters,events=None):
 """Render complete stereo float32 input with normalized host-style parameter maps."""
 audio=np.ascontiguousarray(audio,dtype=np.float32)
 if audio.ndim!=2 or audio.shape[1]!=2:raise ValueError('Expected stereo input')
 events=[] if events is None else events;initial=normalized_array(normalized_parameters);current=initial.copy();frames=[];values=[];last=-1
 for event in events:
  frame=event['frame']
  if frame<last or frame<0 or frame>=len(audio) or int(frame)!=frame:raise ValueError('Bad event schedule')
  current=normalized_array(event['parameters'],current);frames.append(frame);values.append(current.copy());last=frame
 frames=np.asarray(frames,dtype=np.int32);values=np.ascontiguousarray(np.asarray(values,dtype=np.float32).reshape((-1,4)))
 output=np.empty_like(audio);renderer.api(len(audio),audio,output,initial,len(frames),frames,values,int(block),float(rate));return output


def records():
 result=[];index_path=ROOT/'measurements/refinement-v4-2026-12-15/release-0.2.4/run-index.json';index=json.loads(index_path.read_text())
 for run in index['runs']:
  if run['kind'] not in ['grid','matrix']:continue
  rate=run['sample_rate'];inputs=input_directory(index_path,index,run['name'],rate)
  candidate=(index_path.parent/run['candidate']).resolve();reference=(index_path.parent/run['reference']).resolve()
  for case in sorted(candidate.iterdir()):
   if not case.is_dir():continue
   manifest=json.loads((case/'manifest.json').read_text())
   for output in sorted(case.glob('*.wav')):
    result.append({'cohort':'matrix','run':run['name'],'rate':rate,'block':run['block_size'],'case':case.name,'probe':output.name,
     'input':inputs/output.name,'reference':reference/case.name/output.name,'frozen':output,'manifest':case/'manifest.json',
     'parameters':manifest['normalized_parameters'],'events':manifest.get('automation_events',[])})
 holdout=ROOT/'measurements/sample-accuracy-2026-12-14/holdout'
 for rate in [44100,48000,96000]:
  folder=holdout/f'release024final-{rate}'
  for case in sorted(folder.iterdir()):
   if not case.is_dir():continue
   manifest=json.loads((case/'manifest.json').read_text())
   for output in sorted(case.glob('*.wav')):
    result.append({'cohort':'reused108','run':f'reused108-{rate}','rate':rate,'block':128,'case':case.name,'probe':output.name,
     'input':holdout/f'input-{rate}'/output.name,'reference':holdout/f'reference-{rate}'/case.name/output.name,
     'frozen':output,'manifest':case/'manifest.json','parameters':manifest['normalized_parameters'],'events':manifest.get('automation_events',[])})
 return result


def metrics(z,y):
 e=z.astype(float)-y.astype(float);maximum=float(np.max(abs(e)));rms=float(np.sqrt(np.mean(e*e)));ref=float(np.sqrt(np.mean(y.astype(float)**2)))
 return {'max_abs_error':maximum,'rmse':rms,'relative_rms_db':float(20*np.log10(max(rms,1e-20)/max(ref,1e-20))),
  'passes_1e_minus6':maximum<=1e-6,'samples_over_tolerance':int(np.count_nonzero(abs(e)>1e-6))}


def key(record):return (record['cohort'],record['run'],record['case'],record['probe'])
def describe(record):return {k:record[k] for k in ['cohort','run','rate','block','case','probe']}


def evaluate_one(renderer,record,check_frozen=False):
 sr,x=wavfile.read(record['input']);rr,y=wavfile.read(record['reference']);assert sr==rr==record['rate'] and x.shape==y.shape
 z=render_audio(renderer,x,sr,record['block'],record['parameters'],record['events'])
 if not np.isfinite(z).all():raise ValueError('Nonfinite native output')
 result={**describe(record),'silence':bool(not np.any(x)),'metrics':metrics(z,y),
  'native_audio_sha256':hashlib.sha256(z.tobytes()).hexdigest()}
 if check_frozen:
  br,built=wavfile.read(record['frozen']);assert br==sr and built.shape==z.shape
  result['native_vs_frozen_max']=float(np.max(abs(z.astype(float)-built.astype(float))))
  result['native_vs_frozen_equal']=bool(np.array_equal(z,built))
 return result


def summarize(rows,baseline=None):
 summaries=[]
 for cohort in ['matrix','reused108']:
  for rate in [None,44100,48000,96000]:
   for silence in [False,True]:
    rr=[r for r in rows if r['cohort']==cohort and (rate is None or r['rate']==rate) and r['silence']==silence]
    if not rr:continue
    s={'cohort':cohort,'rate':rate,'silence':silence,'cases':len(rr),'passes':sum(r['metrics']['passes_1e_minus6'] for r in rr),
       'mean_rmse':float(np.mean([r['metrics']['rmse'] for r in rr])),'max_abs_error':max(r['metrics']['max_abs_error'] for r in rr),
       'median_relative_rms_db':float(np.median([r['metrics']['relative_rms_db'] for r in rr]))}
    if baseline is not None:
     pairs=[(r,baseline[key(r)]) for r in rr]
     s.update(rms_improved=sum(r['metrics']['rmse']<b['metrics']['rmse'] for r,b in pairs),
      rms_regressed=sum(r['metrics']['rmse']>b['metrics']['rmse'] for r,b in pairs),
      max_improved=sum(r['metrics']['max_abs_error']<b['metrics']['max_abs_error'] for r,b in pairs),
      max_regressed=sum(r['metrics']['max_abs_error']>b['metrics']['max_abs_error'] for r,b in pairs))
    summaries.append(s)
 return summaries


def main():
 if OUT.exists():raise FileExistsError(OUT)
 OUT.mkdir(parents=True);sources={k:sha(p) for k,p in SOURCES.items()};assert sources['baseline']==EXPECTED
 inputs=records();baseline_rows=[];models={};before={'sources':sources,'production':sha(ROOT/'plugins/Fatstack/src/Fatstack.cpp'),
  'header':sha(ROOT/'plugins/Fatstack/src/FastApproxMath.h'),'bridge':hashlib.sha256(BRIDGE.encode()).hexdigest(),
  'records':[{**describe(r),'input':str(r['input']),'reference':str(r['reference']),'frozen':str(r['frozen']),
   'manifest_sha256':sha(r['manifest']),'input_sha256':sha(r['input'])} for r in inputs]}
 dump(OUT/'frozen-before.json',before)
 with tempfile.TemporaryDirectory(prefix='idle-regression-v5-') as td:
  apis=compile_models(SOURCES,td)
  with ThreadPoolExecutor(max_workers=2) as pool:baseline_rows=list(pool.map(lambda r:evaluate_one(apis['baseline'],r,True),inputs))
  dump(OUT/'baseline-equivalence.json',{'rows':baseline_rows,'all_bitwise_equal':all(r['native_vs_frozen_equal'] for r in baseline_rows),
    'maximum_difference':max(r['native_vs_frozen_max'] for r in baseline_rows)})
  if not all(r['native_vs_frozen_equal'] for r in baseline_rows):raise RuntimeError('Native baseline differs from actual frozen VST; prototype scores invalid')
  baseline={key(r):r for r in baseline_rows};models['baseline']={'summary':summarize(baseline_rows),'rows':baseline_rows}
  print('BASELINE_BITWISE_VERIFIED',len(inputs),flush=True)
  for label in ['keep','reset']:
   with ThreadPoolExecutor(max_workers=2) as pool:rows=list(pool.map(lambda r:evaluate_one(apis[label],r),inputs))
   summaries=summarize(rows,baseline);regressions=[]
   for row in rows:
    old=baseline[key(row)]
    if row['metrics']['rmse']>old['metrics']['rmse'] or row['metrics']['max_abs_error']>old['metrics']['max_abs_error']:
     regressions.append({**describe(row),'baseline':old['metrics'],'candidate':row['metrics']})
   models[label]={'summary':summaries,'rows':rows,'regressions':regressions};dump(OUT/f'{label}-results.json',models[label]);print(label,json.dumps([r for r in summaries if r['rate'] is None]),flush=True)
 after={'sources':{k:sha(p) for k,p in SOURCES.items()},'production':sha(ROOT/'plugins/Fatstack/src/Fatstack.cpp'),'header':sha(ROOT/'plugins/Fatstack/src/FastApproxMath.h'),'bridge':hashlib.sha256(BRIDGE.encode()).hexdigest()}
 assert all(after[k]==before[k] for k in after)
 reentry=[]
 for label in ['baseline','keep','reset']:
  selected=[r for r in models[label]['rows'] if r['cohort']=='reused108' and r['probe']=='activity_idle_reentry.wav'];reentry.append({'model':label,'cases':len(selected),'mean_rmse':float(np.mean([r['metrics']['rmse'] for r in selected])),'max_abs_error':max(r['metrics']['max_abs_error'] for r in selected)})
 report={'scope':'Frozen private native prototypes, no fitting or product edits. Full raw samples, no alignment/trim/level normalization; silence separate.',
  'baseline_equivalence':'all native baseline outputs must be bitwise equal to actual frozen0.2.4 VST before prototypes score',
  'tolerance':1e-6,'before':before,'after':after,'models':models,'reentry_selection':reentry}
 dump(OUT/'results.json',report);print('REENTRY',json.dumps(reentry),flush=True)
 lines=['# Frozen idle-gate native regression','',report['scope'],'','Baseline equivalence is recorded in baseline-equivalence.json. All failures/regressions are retained.','',
  '| Cohort | Rate | Model | Audio cases | Pass | Mean RMS | Max sample | RMS improved/regressed | Max improved/regressed |',
  '|---|---|---|---:|---:|---:|---:|---:|---:|']
 for label in ['baseline','keep','reset']:
  for row in models[label]['summary']:
   if row['silence']:continue
   lines.append(f"| {row['cohort']} | {row['rate'] or 'all'} | {label} | {row['cases']} | {row['passes']} | {row['mean_rmse']:.9g} | {row['max_abs_error']:.9g} | {row.get('rms_improved','-')}/{row.get('rms_regressed','-')} | {row.get('max_improved','-')}/{row.get('max_regressed','-')} |")
 lines+=['','Reentry selection uses only the already reused activity_idle_reentry.wav cohort; no fresh validation was rendered here.']
 (OUT/'REPORT.md').write_text('\n'.join(lines)+'\n')

if __name__=='__main__':main()
