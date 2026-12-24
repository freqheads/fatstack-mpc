from pathlib import Path
import ctypes,json,sys,re
import numpy as np
from dsp_lab.provenance import sha256,write_json
from dsp_lab.workspace import audio_workspace
A=Path(__file__).resolve().parent;O=Path('/private/tmp/fatstack-r3-017');P=json.loads((A/'PLAN.json').read_text());fp=np.ctypeslib.ndpointer(np.float32,flags='C_CONTIGUOUS')
s=ctypes.CDLL(str(O/'stages.dylib'));s.stages.argtypes=[fp,ctypes.c_int,ctypes.c_int,fp,fp,fp,fp,fp]
c=ctypes.CDLL('/private/tmp/fatstack-r3-078/capture.dylib');c.postgain.restype=ctypes.c_float;c.multiply.argtypes=[ctypes.c_float,ctypes.c_float];c.multiply.restype=ctypes.c_float
rows=[];records={};fail=[];paths=[A/'PLAN.json',A/'stages.cpp',Path(__file__),O/'stages.dylib',Path('/private/tmp/fatstack-r3-guardband/fixed.dylib')]
def band(v,f,which):
 z=np.fft.rfft(v.astype(float),axis=0);freq=np.fft.rfftfreq(len(v),1/(48000*f));w=np.ones(len(z))*2;w[0]=1;w[-1]=1;mask=freq>24000 if which=='image' else freq<=24000
 return float(np.sum(abs(z[mask])**2*w[mask,None])/(len(v)**2*v.shape[1]))
def component(v,f,hz,start,stop,delay):
 ix=np.arange(start*f,stop*f);z=2*np.mean(v[ix]*np.exp(-2j*np.pi*hz*(ix/f-delay)/48000)[:,None],axis=0);return [{'magnitude':float(abs(a)),'phase_rad':float(np.angle(a))}for a in z]
for worker,key,hz,begin,end in [('078','48000_two_tone',21000,3072,5376),('014','22007.8Hz_3',22007.8125,1664,5760)]:
 path=Path('/private/tmp/fatstack-r3-'+worker+'/records.npz');paths.append(path);data=np.load(path);cap=data[key+'_capture'];n=len(cap);knees=np.ascontiguousarray(cap[:,2],np.float32)
 for f in P['factors']:
  stages=[np.empty((n*f,2),'f4') for _ in range(3)];out=np.empty((n,2),'f4')
  for ch in range(2):
   x=np.ascontiguousarray(cap[:,ch],np.float32);arr=[np.empty(n*f,'f4')for _ in range(3)];y=np.empty(n,'f4');s.stages(x,n,f,knees,*arr,y)
   for d,v in zip(stages,arr):d[:,ch]=v
   for i in range(n):
    ix=i-32;out[i,ch]=np.float32((c.multiply(y[i],c.postgain())if ix>=0 and cap[ix,7] else y[i])*(cap[ix,3]if ix>=0 else 1))
  actual=data[key+('_fixed'+str(f)+'x'if worker=='078'else '_fixed'+str(f))];err=out.astype(float)-actual
  proto=np.array([float.fromhex(t[:-1]) for t in re.findall(r'-?0x[0-9a-f.]+p[+-][0-9]+f',Path('/private/tmp/fatstack-r3-guardband/src/GuardbandCoefficients.h').read_text())]);taps=proto[::8//f]*(8//f)
  transfer={}
  for label,h in [('desired_1k',1000),('desired_21k',21000),('desired_22k',22007.8125),('image_27k',27000)]:
   z=np.sum(taps*np.exp(-2j*np.pi*h*np.arange(len(taps))/(48000*f)));transfer[label]={'hz':h,'single_filter_gain_db':float(20*np.log10(max(abs(z),1e-300))),'phase_after_declared16_base_delay_rad':float(np.angle(z*np.exp(2j*np.pi*h*16/48000)))}
  up,clip,filtered=stages;before=band(clip,f,'image');after=band(filtered,f,'image');upimage=band(up,f,'image');upbase=band(up,f,'base')
  row={'case':worker+':'+key,'factor':f,'reconstruction_peak':float(abs(err).max()),'reconstruction_rms':float(np.sqrt(np.mean(err**2))),'preclip_baseband_energy':upbase,'preclip_image_energy':upimage,'preclip_image_to_base_db':float(10*np.log10(max(upimage,1e-300)/max(upbase,1e-300))),'postclip_above_base_nyquist_energy':before,'filtered_before_decimation_above_base_nyquist_energy':after,'output_filter_above_nyquist_energy_change_db':float(10*np.log10(max(after,1e-300)/max(before,1e-300))),'components':{},'analytic_coefficient_transfer':transfer}
  for label,h in [('desired_fundamental',hz),('desired_lowband_difference',1000),('image_Fs_minus_fundamental',48000-hz),('folded_second_harmonic_witness',abs(48000-2*hz))]:
   row['components'][label]={'hz':h,'preclip':component(up,f,h,begin,end,16),'postclip':component(clip,f,h,begin,end,16),'filtered':component(filtered,f,h,begin,end,32)}
  if row['reconstruction_peak']>1e-5:fail.append({'case':row['case'],'factor':f,'gate':'stage_reconstruction_peak<=1e-5','value':row['reconstruction_peak']})
  rows.append(row)
  for name,v in zip(['preclip','postclip','filtered'],stages):records[f'{worker}_{f}_{name}']=v
  records[f'{worker}_{f}_reconstruction']=out
with audio_workspace()as w:
 p=w/'stages.npz';np.savez(p,**records);(O/'stages.npz').write_bytes(p.read_bytes())
paths+=[O/'stages.npz',Path(sys.executable),Path('/private/tmp/fatstack-r3-guardband/src/GuardbandCoefficients.h')]
paths+=list(Path('/private/tmp/fatstack-r3-vector-hermite/dsp-lab/src/dsp_lab/include/dsp_lab').glob('runtime_*fir*f32.hpp'))
paths+=[Path('/private/tmp/fatstack-r3-vector-hermite/dsp-lab/src/dsp_lab/include/dsp_lab/runtime_hermite_tanh_block.hpp')]
write_json(A/'result.json',{'worker_id':'017','question':'Separate interpolation image rejection before tanh from postclip highband rejection on actual limiter captures.','kind':'actual_stage_analysis','status':'complete_with_reconstruction_limits'if fail else'complete','method':P,'commands':['clang++ -std=c++17 -O2 -ffp-contract=off -fno-fast-math -DARM_MATH_NEON -isystem /Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1 -I/private/tmp/fatstack-r3-vector-hermite/dsp-lab/src/dsp_lab/include -I/private/tmp/fatstack-r2-cmsis/Include -I/private/tmp/fatstack-r3-guardband/src -shared -dynamiclib '+str(A/'stages.cpp')+' /private/tmp/fatstack-r3-guardband/fixed.dylib -o '+str(O/'stages.dylib'),sys.executable+' '+str(Path(__file__))],'hashes':{str(p):sha256(p)for p in paths if p.exists()},'scalar_metrics':rows,'full_failures':fail,'conclusion':'Preclip images and postclip out-of-baseband energy are separate quantities. Output rejection cannot reverse image-driven nonlinear lowband products or lost desired HF content. Per-stage desired and witness components retained; no alias-exclusive claim.','limitations':['Complete original stereo records used for primary stage energy/reconstruction; finite-window components secondary.','Postclip highband contains desired out-of-baseband harmonics and images; residual highband energy is a pre-folding risk measure, not exclusively aliases.','Two retained cases and factors2/4/8 only; no convergence oracle or whole-plugin fidelity certificate.','Existing shared CMSIS FIR/Hermite APIs reused directly; no generic new API or DSP Lab patch needed.','No CPU measurements, hardware, listening, production, pins or device changes.'],'artifacts':{'runnable':str(Path(__file__)),'raw_stages':str(O/'stages.npz')}})
print(json.dumps({'failures':fail,'metrics':[{k:r[k]for k in ['case','factor','reconstruction_peak','preclip_image_to_base_db','output_filter_above_nyquist_energy_change_db']}for r in rows]},indent=2))
