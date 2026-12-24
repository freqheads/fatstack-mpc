"""Frozen Fatstack physical-edge design adapter; no audio or CPU measurements."""
from pathlib import Path
import sys,json,re
import numpy as np
import scipy
from scipy.signal import freqz
sys.path.insert(0,'/private/tmp/fatstack-r4-043/dsp-lab/src')
from dsp_lab.constrained_fir import phase_constrained_lowpass
from dsp_lab.provenance import sha256,write_json
HERE=Path(__file__).resolve().parent
PLAN=json.loads((HERE/'PLAN.json').read_text())
def physical_prototype(rate):
 if not np.isfinite(rate) or rate<=40000:raise ValueError('20kHz pass edge must be strictly below base Nyquist')
 return phase_constrained_lowpass(257,8,20000/rate,(rate-20000)/rate)
def nested(p,factor):
 if factor not in (2,4,8):raise ValueError('unsupported factor')
 stride=8//factor
 return (p[::stride].astype(np.float64)*stride).astype(np.float32)
def measure(h,rate,factor,pass_hz,stop_hz):
 f,H=freqz(h.astype(np.float64),worN=131073,fs=rate*factor)
 db=20*np.log10(np.maximum(abs(H),1e-300))
 probes={}
 for hz in (18000,18375,20000,20050,22050,24000,24100,28000):
  _,v=freqz(h.astype(np.float64),worN=[hz],fs=rate*factor)
  probes[str(hz)]={'individual_db':float(20*np.log10(abs(v[0]))),'pair_db':float(40*np.log10(abs(v[0]))),'pair_with_unconditional_postgain_db':float(40*np.log10(abs(v[0]))-.1)}
 return {'taps':len(h),'pair_group_delay_base_frames':(len(h)-1)/factor,'pair_support_base_frames':2*(len(h)-1)/factor,'individual_pass_max_abs_db':float(abs(db[f<=pass_hz]).max()),'pair_pass_max_abs_db':float(abs(2*db[f<=pass_hz]).max()),'individual_stop_max_db':float(db[f>=stop_hz].max()),'phase_dc_error':float(max(abs(h[r::factor].astype(float).sum()*factor-1) for r in range(factor))),'symmetry_max_error':float(abs(h-h[::-1]).max()),'max_interpolation_phase_l1':float(max(abs(h[r::factor].astype(float)).sum()*factor for r in range(factor))),'probes_hz':probes,'coefficient_sha256':__import__('hashlib').sha256(h.astype('<f4').tobytes()).hexdigest()}
text=Path('/private/tmp/fatstack-r3-post-balanced/src/GuardbandCoefficients.h').read_text()
base=np.array([float.fromhex(s[:-1]) for s in re.findall(r'-?0x[0-9a-f.]+p[+-][0-9]+f',text)],dtype=np.float32)
assert len(base)==257
rows=[];coefficients={};failures=[]
for rate in PLAN['rates']:
 p,solver=physical_prototype(rate);p=p.astype(np.float32);coefficients[str(rate)]=[float(v) for v in p]
 for factor in PLAN['factors']:
  for name,proto in [('corrected_baseline',base),('physical_edges',p)]:
   h=nested(proto,factor);m=measure(h,rate,factor,20000,rate-20000)
   row={'rate':rate,'factor':factor,'name':name,'pass_hz':20000,'stop_hz':rate-20000,'metrics':m,'solver':solver if name=='physical_edges' else None}
   row['engineering_failures']=[]
   for metric,limit in PLAN['historical_engineering_gates'].items():
    if m[metric]>limit:row['engineering_failures'].append({'metric':metric,'actual':m[metric],'limit':limit})
   rows.append(row)
   if row['engineering_failures']:failures.append({'rate':rate,'factor':factor,'name':name,'failures':row['engineering_failures']})
negative=[]
for rate in [8000,40000,float('nan'),float('inf')]:
 try:physical_prototype(rate);negative.append(False)
 except ValueError:negative.append(True)
try:nested(base,3);negative.append(False)
except ValueError:negative.append(True)
write_json(HERE/'coefficients.json',coefficients)
# Exact static tables are Fatstack-specific coefficient design, not shared infrastructure.
header=['#pragma once','#include <array>','#include <vector>','#include <stdexcept>','namespace fatstackPhysicalEdges043 {']
for rate,values in coefficients.items():
 header.append('inline constexpr std::array<float,257> p'+rate+'={'+','.join(float(v).hex()+'f' for v in values)+'};')
header+=['inline std::vector<double> taps(int rate,int factor) {','if(factor!=2&&factor!=4&&factor!=8)throw std::invalid_argument("factor");','const std::array<float,257>* p=nullptr;','if(rate==44100)p=&p44100;else if(rate==48000)p=&p48000;else throw std::invalid_argument("unqualified sample rate");','int stride=8/factor;std::vector<double> result;result.reserve(32*factor+1);','for(unsigned i=0;i<p->size();i+=stride)result.push_back(double((*p)[i])*stride);return result;','}','}']
(HERE/'PhysicalGuardbandCoefficients.h').write_text('\n'.join(header)+'\n')
result={'status':'offline_physical_rate_design_complete','worker':'043','plan':PLAN,'rows':rows,'failures':failures,'invalid_controls':negative,'all_invalid_rejected':all(negative),'versions':{'numpy':np.__version__,'scipy':scipy.__version__},'commands':['OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1 /private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-efficiency-round4/agents/043/run.py'],'limits':PLAN['limits'],'files':{str(p):sha256(p) for p in [HERE/'PLAN.json',HERE/'LOCK.json',HERE/'run.py',HERE/'coefficients.json',HERE/'PhysicalGuardbandCoefficients.h',Path('/private/tmp/fatstack-r4-043/dsp-lab/src/dsp_lab/constrained_fir.py')]}}
write_json(HERE/'result.json',result)
for r in rows:print(json.dumps({'rate':r['rate'],'factor':r['factor'],'name':r['name'],'pair20k_db':r['metrics']['probes_hz']['20000']['pair_db'],'pair_pass_abs_db':r['metrics']['pair_pass_max_abs_db'],'stop_db':r['metrics']['individual_stop_max_db'],'failures':r['engineering_failures']}))
