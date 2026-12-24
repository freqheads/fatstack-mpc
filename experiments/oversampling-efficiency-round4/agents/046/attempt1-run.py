from pathlib import Path
import json,hashlib,datetime,subprocess,shutil,sys
import numpy as np
from scipy.signal import firwin,freqz
sys.path.insert(0,'/private/tmp/fatstack-r4-046/dsp-lab/src')
from dsp_lab import signals
P=Path(__file__).resolve().parent; T=Path('/private/tmp/fatstack-r4-046'); D=T/'dsp-lab'
lengths={2:[65],4:[49,33],8:[49,17,33]}
taps={}
for factor,ls in lengths.items():
 taps[factor]=[]
 for n in ls:
  h=firwin(n,.5,window=('kaiser',8.),scale=False);m=n//2
  h[np.arange(n)%2==m%2]=0;h[m]=.5
  non=np.arange(n)!=m;h[non]*=.5/h[non].sum()
  taps[factor].append(h.astype(np.float32))
header='#pragma once\n#include <vector>\ninline std::vector<std::vector<float>> coefficients(int factor){switch(factor){\n'
for factor,ts in taps.items():
 header+=f'case {factor}:return '+'{'+','.join('{'+','.join(float(x).hex()+'f' for x in h)+'}' for h in ts)+'};\n'
header+='default: throw 1;}}\n';(T/'coeffs.hpp').write_text(header);(P/'coeffs.hpp').write_text(header)
plan=dict(worker='046',utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),mechanism='Real sequence of 2x halfband interpolation stages then reversed decimation stages, using maintained FirF32 and PolyphaseFirF32. No sparse backend or symmetry arithmetic rewrite.',lengths=lengths,delay='sum((Nstage-1)/2**(stage+1)) base frames for complete pair =32, support64',design='One frozen Kaiser beta8 halfband per declared length; exact structural zeros, center0.5, offcenter DC normalization, Float32 quantization; no retuning',rates=[44100,48000],factors=[2,4,8],frequencies=[18000,18375,20000],gate='Retained isolated engineering gates pair pass maximum absolute dB<=0.1 through20k, first-image stop max<=-75dB fromfs−20k tofs; not audibility/product approval',runtime='portable Float32 shared FIR, not CMSIS or full plugin; no clipper; baseline fixedpostgain remains outside this resampling-pair probe',tests='impulse full256frames, sinusoidal HF stereo full1024frames, reset and independently arranged scalar zero-insertion convolution, both arithmetic policies',limits=['no actualCMSIS','no nonlinear/fullwrapper/CPU/listening/ARM','changed response not preservation','existing8kColor44.1startup unresolved'])
(P/'PLAN.json').write_text(json.dumps(plan,indent=2)+'\n')
probe=r'''
#include <dsp_lab/runtime_halfband_chain.hpp>
#include "coeffs.hpp"
#include <iostream>
#include <cstring>
#include <cmath>
int main(){int failures=0;unsigned checks=0,nonzero=0;for(int factor:{2,4,8}){
 auto ts=coefficients(factor);dsp_lab::runtime::HalfbandChain chain;chain.configure(ts);
 std::vector<dsp_lab::runtime::FirF32> u(ts.size()),d(ts.size());unsigned n=1;
 for(unsigned s=0;s<ts.size();++s){auto h=ts[s];for(auto& v:h)v*=2;u[s].configure(h,2*n);d[s].configure(ts[s],2*n,2);n*=2;}
 for(int frame=0;frame<1280;++frame){if(frame==256){chain.reset();for(auto& f:u)f.reset();for(auto& f:d)f.reset();}
 float input=frame<256?(frame==0?1.f:0.f):float(.7*std::sin(frame*2.84)+.1*std::sin(frame*.17));
 float out=0;chain.process(input,out);std::array<float,8>a{},b{};a[0]=input;n=1;
 for(unsigned s=0;s<ts.size();++s){for(unsigned i=n;i-->0;){a[2*i]=a[i];a[2*i+1]=0;}u[s].process(a.data(),b.data(),n*2);n*=2;std::copy_n(b.data(),n,a.data());}
 for(unsigned s=ts.size();s-->0;){d[s].process(a.data(),b.data(),n);n/=2;std::copy_n(b.data(),n,a.data());}
 ++checks;if(std::memcmp(&out,a.data(),4))++failures;if(out!=0)++nonzero;
 }
 }
 std::cout<<"{\"checks\":"<<checks<<",\"mismatches\":"<<failures<<",\"nonzero\":"<<nonzero<<"}\n";
 return failures!=0;
}'''
(P/'probe.cpp').write_text(probe);(T/'probe.cpp').write_text(probe)
files=[P/'PLAN.json',P/'probe.cpp',T/'coeffs.hpp',D/'src/dsp_lab/include/dsp_lab/runtime_halfband_chain.hpp']
(P/'LOCK.json').write_text(json.dumps({str(f):hashlib.sha256(f.read_bytes()).hexdigest() for f in files},indent=2)+'\n')
records=[]
for rate in plan['rates']:
 for factor,ts in taps.items():
  grid=np.linspace(0,rate/2,16385);z=np.ones(grid.size,dtype=complex)
  image=np.linspace(rate-20000,rate,8193);zi=np.ones(image.size,dtype=complex)
  points=np.array(plan['frequencies'],float);zp=np.ones(points.size,dtype=complex)
  for s,h in enumerate(ts,1):
   z*=freqz(h,worN=2*np.pi*grid/(rate*2**s))[1]
   zi*=freqz(h,worN=2*np.pi*image/(rate*2**s))[1]
   zp*=freqz(h,worN=2*np.pi*points/(rate*2**s))[1]
  db=40*np.log10(np.maximum(abs(z),1e-300)); stop=20*np.log10(np.maximum(abs(zi),1e-300));pdb=40*np.log10(np.maximum(abs(zp),1e-300))
  passerr=float(np.max(abs(db[grid<=20000])));stopmax=float(stop.max())
  records.append(dict(rate=rate,factor=factor,lengths=lengths[factor],delay_frames=sum((len(h)-1)/2**s for s,h in enumerate(ts,1)),support_frames=sum((len(h)-1)/2**(s-1) for s,h in enumerate(ts,1)),pair_pass_max_abs_db=passerr,first_image_stop_max_db=stopmax,point_pair_db=dict(zip(map(str,plan['frequencies']),map(float,pdb))),passes_old_response_gate=passerr<=.1 and stopmax<=-75,coefficient_nonzeros=sum(np.count_nonzero(h) for h in ts)))
runs=[]
for policy,flags in [('off',['-ffp-contract=off','-fno-fast-math']),('sdkdefault',[])]:
 argv=['clang++','-std=c++17','-O2','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(D/'src/dsp_lab/include'),'-I'+str(T),*flags,str(T/'probe.cpp'),'-o',str(T/policy)]
 b=subprocess.run(argv,capture_output=True,text=True);r=dict(policy=policy,command=argv,compile_exit=b.returncode,stderr=b.stderr)
 if not b.returncode:
  p=subprocess.run([str(T/policy)],capture_output=True,text=True);r.update(exit=p.returncode,stdout=p.stdout,stderr_run=p.stderr)
 runs.append(r)
(P/'runs.json').write_text(json.dumps(runs,indent=2)+'\n')
(P/'result.json').write_text(json.dumps(dict(status='complete',worker='046',plan=plan,records=records,runs=runs,conclusion='Multistage execution implemented; fixed32frame delay achieved but physicalHF gates fail. This is not a transparent or accepted replacement.',hashes={str(f):hashlib.sha256(f.read_bytes()).hexdigest() for f in files}),indent=2)+'\n')
print(json.dumps(dict(records=records,runs=runs),indent=2))
