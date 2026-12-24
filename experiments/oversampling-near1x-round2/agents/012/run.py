from pathlib import Path
import subprocess,json,difflib
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256,write_json
H=Path(__file__).resolve().parent; O=Path('/private/tmp/fatstack-r2-012'); I=O/'dsp-lab/src/dsp_lab/include/dsp_lab'; I.mkdir(parents=True,exist_ok=True)
header=r'''// SPDX-License-Identifier: MIT
#pragma once
#include <algorithm>
#include <cmath>
#include <cstddef>
#include <limits>
namespace dsp_lab::runtime {
struct FloatDotInterval {double lower=0,upper=0;bool valid=false;};
// Signed newest-first Float dot interval; finite disjoint interval arrays.
// Explicit separate Float multiply/add under round-to-nearest, gradual underflow.
// Reject potential overflow. No allocation/state/latency. nextafter widens setup
// arithmetic; gamma_(2*n) bounds Float arithmetic plus n*FLT_MIN for underflow.
inline FloatDotInterval boundFloatDot(const float* coeff,const float* low,const float* high,std::size_t n) noexcept {
 if(!coeff||!low||!high||!n||n>65535)return {};
 long double lo=0,hi=0,absolute=0;const auto inf=std::numeric_limits<long double>::infinity();
 for(std::size_t k=0;k<n;++k){if(!std::isfinite(coeff[k])||!std::isfinite(low[k])||!std::isfinite(high[k])||low[k]>high[k])return {};
  long double a=(long double)coeff[k]*low[k],b=(long double)coeff[k]*high[k];
  lo=std::nextafter(lo+std::min(a,b),-inf);hi=std::nextafter(hi+std::max(a,b),inf);
  absolute=std::nextafter(absolute+std::max(std::abs(a),std::abs(b)),inf);
 }
 const long double nu=2*n*std::numeric_limits<float>::epsilon()/2;
 const long double error=nu/(1-nu)*absolute+2*n*(long double)std::numeric_limits<float>::min();
 if(absolute+error>std::numeric_limits<float>::max())return {};
 return {std::nextafter(double(lo-error),-std::numeric_limits<double>::infinity()),std::nextafter(double(hi+error),std::numeric_limits<double>::infinity()),true};
}
}
'''
(I/'runtime_float_dot_interval.hpp').write_text(header)
probe=r'''#include <dsp_lab/runtime_float_dot_interval.hpp>
#include <dsp_lab/runtime_dynamics.hpp>
#include <dsp_lab/runtime_fir_f32.hpp>
#include <vector>
#include <iostream>
#include <fstream>
#include <algorithm>
#include <cassert>
int main(){std::ofstream inputs("/private/tmp/fatstack-r2-012/inputs.bin",std::ios::binary);long checks=0,violations=0,certified=0,falseSafe=0,negative=0;double firstActual=0,firstLower=0;int firstFactor=0;
for(int f:{2,4,8}){std::vector<double>b(32*f+1);double sum=0;const double pi=std::acos(-1.);
 for(int k=0;k<int(b.size());++k){double t=k-double(b.size()-1)/2,c=.46/f;b[k]=(t==0?2*c:std::sin(2*pi*c*t)/(pi*t))*(.42-.5*std::cos(2*pi*k/(b.size()-1))+.08*std::cos(4*pi*k/(b.size()-1)));sum+=b[k];}
 std::vector<float> coeff(b.size());for(int k=0;k<int(b.size());++k)coeff[k]=float(b[k]/sum*f);
 for(int pattern=0;pattern<12;++pattern){std::vector<float>x(1024),y(1024*f);for(int n=0;n<1024;++n){float v=0;switch(pattern){case 0:v=20;break;case 1:v=-20;break;case 2:v=n<512?-20:20;break;case 3:v=n<512?20:-20;break;case 4:v=n==511?100:0;break;case 5:v=(n&1)?20:-20;break;case 6:v=n<512?0:20;break;case 7:v=n<512?20:0;break;case 8:v=20+std::sin(n*.1);break;case 9:v=-20+std::sin(n*.1);break;case 10:v=std::sin(n*.9)*2;break;default:v=((n*7919)%65521)/1024.f-32;}x[n]=v;}
 inputs.write(reinterpret_cast<const char*>(x.data()),x.size()*sizeof(float));dsp_lab::runtime::PolyphaseFirF32<dsp_lab::runtime::FirF32> up;up.configure(coeff,f,1024);assert(up.process(x.data(),y.data(),x.size()));
 for(int n=0;n<1024;++n)for(int p=0;p<f;++p){std::vector<float> c,l,h;for(int k=p,j=0;k<int(coeff.size());k+=f,++j){c.push_back(coeff[k]);float v=n>=j?x[n-j]:0;float width=(pattern>=8?.125f:0);l.push_back(v-width);h.push_back(v+width);}auto z=dsp_lab::runtime::boundFloatDot(c.data(),l.data(),h.data(),c.size());assert(z.valid);float actual=y[n*f+p];++checks;if(actual<z.lower||actual>z.upper)++violations;
 float knee=.9f;float lower=std::nextafter(float(z.lower),-INFINITY),upper=std::nextafter(float(z.upper),INFINITY);bool pos=lower>0&&dsp_lab::runtime::softClip(lower,knee)==1.f;bool neg=upper<0&&dsp_lab::runtime::softClip(upper,knee)==-1.f;
 if(pos||neg){++certified;if(dsp_lab::runtime::softClip(actual,knee)!=(pos?1.f:-1.f))++falseSafe;}
 // Deliberately wrong current-sample-only signed endpoint detector.
 if(x[n]>=20&&dsp_lab::runtime::softClip(actual,knee)!=1.f){++negative;if(!firstFactor){firstFactor=f;firstActual=actual;firstLower=z.lower;}}
 }
 }
}
float a=1,l=2,h=1;assert(!dsp_lab::runtime::boundFloatDot(&a,&l,&h,1).valid);std::cout<<"{\"interval_checks\":"<<checks<<",\"interval_violations\":"<<violations<<",\"signed_plateau_certifications\":"<<certified<<",\"false_safe_certificates\":"<<falseSafe<<",\"current_only_false_safe\":"<<negative<<",\"first_witness_factor\":"<<firstFactor<<",\"first_witness_actual\":"<<firstActual<<",\"first_witness_lower_bound\":"<<firstLower<<"}\n";
return violations||falseSafe||!negative;}
'''
S=O/'probe.cpp';S.write_text(probe); common=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(I.parent),'-I/private/tmp/fatstack-r2-001/dsp-lab/src/dsp_lab/include','-I'+str(get_include())]
cmd=common+[str(S),'-o',str(O/'probe')];subprocess.run(cmd,check=True,capture_output=True);r=subprocess.run([str(O/'probe')],check=True,capture_output=True,text=True);metrics=json.loads(r.stdout)
cmdsan=common+['-fsanitize=address,undefined',str(S),'-o',str(O/'probe-san')];subprocess.run(cmdsan,check=True,capture_output=True);s=subprocess.run([str(O/'probe-san')],check=True,capture_output=True,text=True);assert json.loads(s.stdout)==metrics
D=O/'dsp-lab/docs/api/float_dot_interval.md';D.parent.mkdir(parents=True,exist_ok=True);D.write_text('''# Signed Float dot intervals\n\nboundFloatDot(coeff,low,high,n) takes newest-first Float coefficient and input interval arrays, n1..65535. Returns double lower/upper and valid. Caller owns arrays; no allocation/state/latency. Invalid/nonfinite/reversed intervals and possible Float overflow return invalid. Explicit separate multiply/add round-to-nearest with gradual underflow is required; FMA/FTZ/other arithmetic is not qualified. Signed coefficients select input interval endpoints. Outward setup arithmetic and gamma2n summation allowance widen the result; finite native tests are not a formal floating-point verification. The caller must include ALL retained interpolation history and appropriate knee metadata. Only then can a separately qualified monotone clipper endpoint policy infer a signed plateau. No omission of clipping/downsampling history is authorized. Example coefficient1, interval[2,3] encloses both endpoints.\n''')
T=O/'dsp-lab/tests/cpp/float_dot_interval.cpp';T.parent.mkdir(parents=True,exist_ok=True);T.write_text(probe)
patch=''.join(''.join(difflib.unified_diff([],p.read_text().splitlines(True),fromfile='/dev/null',tofile='b/'+p.relative_to(O/'dsp-lab').as_posix())) for p in [I/'runtime_float_dot_interval.hpp',D,T]);(H/'dsp-lab.patch').write_text(patch)
result={'worker_id':'012','question':'History-aware signed interpolation interval bounds for exact Float saturation plateaus','kind':'experiment','status':'isolated_native_contract_tested','method':'Actual001PolyphaseFirF32 coefficients and kernel;12startup/step/impulse/alternating/nearconstant/random-pattern records at2/4/8; bound everyphase using ALL33retainednewestfirstinputs. Signed coefficient intervals widened for FloatorderedMAC. Endpoint check uses actual sharedFloatsoftClip knee.9 and conservative downward/upward Float casts. Deliberately incorrect current-input-only certificate retained. No selectedsamplesremoved; every native interpolator sample tested.','commands':[cmd,[str(O/'probe')],cmdsan,[str(O/'probe-san')]],'scalar_results':metrics,'hashes':{'recipe':sha256(Path(__file__)),'inputs':sha256(O/'inputs.bin'),'probe_source':sha256(S),'probe_binary':sha256(O/'probe'),'shared_header':sha256(I/'runtime_float_dot_interval.hpp'),'001_fir_header':sha256(Path('/private/tmp/fatstack-r2-001/dsp-lab/src/dsp_lab/include/dsp_lab/runtime_fir_f32.hpp')),'shared_dynamics':sha256(get_include()/'dsp_lab/runtime_dynamics.hpp')},'conclusion':'History-aware interval certificate had no observed violations or false-safe plateau decisions; current-sample-only signed saturation certificate fails startup and control-independent history transitions. Full state/downsampler advancement remains separately required.','candidate_path':str(I/'runtime_float_dot_interval.hpp'),'limits':['Isolated nativeAppleARM64 interpolation/clipper contract, not fullwrapper integration or controller/cadence/cost measurement.','No CPUtimings/MPC/listening/quality-over1x claim.','Finite tests plus algebraic gamma allowance do not establish universal floating-point proof or alternateFMA/FTZ arithmetic.','Dynamic knee must be bounded over everyhighratesample; knee.9 fixedhere. Plateau eligibility does not authorize ignoring downsampler history or changing legacygraph.']}
write_json(H/'result.json',result);print(json.dumps(metrics))
