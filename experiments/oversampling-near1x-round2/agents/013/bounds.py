"""Exact-rational Taylor remainder certificate and Fatstack-specific curve checks."""
from pathlib import Path
from fractions import Fraction
from math import factorial
import json,subprocess,difflib
from dsp_lab.provenance import sha256,write_json
HERE=Path(__file__).resolve().parent;OUT=Path('/private/tmp/fatstack-r2-013');shared=OUT/'dsp-lab';inc=shared/'src/dsp_lab/include/dsp_lab'
p=[0,1]
for _ in range(9):
 d=[(i+1)*p[i+1] for i in range(len(p)-1)];q=[0]*(len(d)+2)
 for i,v in enumerate(d):q[i]+=v;q[i+2]-=v
 p=q
M=sum(Fraction(abs(v),4**i) for i,v in enumerate(p));real=M*Fraction(1,4**9*factorial(9));terms=Fraction(1,4)+Fraction(1,3*4**3)+Fraction(2,15*4**5)+Fraction(17,315*4**7);u=Fraction(1,2**24);gamma20=20*u/(1-20*u);rounding=gamma20*terms
bound={'P9_coefficients_ascending':p,'interval':'abs(x)<=1/4','M9_absolute_polynomial_bound':str(M),'real_remainder_exact_rational':str(real),'real_remainder_upper':float(real),'IEEE_binary32_rounding_bound_gamma20':float(rounding)+1e-42,'combined_primitive_bound':float(real+rounding)+1e-42,'rounding_assumptions':'Round-to-nearest, finite inputs, binary32, separate Float operators/contractionoff; gamma20 conservatively covers10arithmeticoperations+3coefficientroundings, additive1e-42underflow allowance. stdtanh library error separate; preservation measured against libm not real math.','full_scaled_clip_real_error_bound':'(1-knee)*real_remainder; Floatmappingrounding separate; exact identity/fallback branches unchanged.'}
test=shared/'tests/cpp/full_curve.cpp';test.write_text(r'''#include <dsp_lab/runtime_tanh_taylor.hpp>
#include <dsp_lab/runtime_dynamics.hpp>
#include <cstdio>
#include <algorithm>
float candidate(float x,float k){x=dsp_lab::runtime::finiteSaturate(x);k=std::isfinite(k)?std::clamp(k,0.f,1.f):1.f;if(std::abs(x)<k)return x;float s=1.f-k;if(!(s>0))return std::clamp(x,-1.f,1.f);return std::copysign(std::fma(dsp_lab::runtime::tanhTaylorBounded((std::abs(x)-k)/s),s,k),x);}
float unguarded(float x){float z=x*x;return x*(1.f+z*(-1.f/3.f+z*(2.f/15.f-z*(17.f/315.f))));}
int main(){double worst=0;unsigned neq=0;float ks[]={0.f,.1f,.5f,.9f,.99f,1.f};for(float k:ks)for(unsigned i=0;i<=1000000;i++){float x=-4.f+8.f*i/1000000.f;double e=std::abs(double(candidate(x,k))-dsp_lab::runtime::softClip(x,k));worst=std::max(worst,e);neq+=e!=0;}printf("%.12g %u %.12g %.12g\n",worst,neq,double(std::abs(unguarded(1.f)-std::tanh(1.f))),double(std::abs(unguarded(3.f)-std::tanh(3.f))));}''')
r=json.loads((HERE/'result.json').read_text());base=r['commands'][0];cmd=base[:-3]+[str(test),'-o',str(OUT/'full_curve')];subprocess.run(cmd,check=True,capture_output=True);z=subprocess.check_output([str(OUT/'full_curve')],text=True).split();bound['native_full_curve']={'grid_samples':6000006,'max_abs_error_vs_production_float':float(z[0]),'unequal':int(z[1]),'input_domain':'[-4,4] sixknees0,.1,.5,.9,.99,1','unguarded_polynomial_negative_controls':{'at1_error':float(z[2]),'at3_error':float(z[3])}}
write_json(HERE/'bound.json',bound);r['derivative_certificate']=bound;r['commands'].append(cmd);r['commands'].append([str(OUT/'full_curve')]);r['hashes']['bounds_recipe']=sha256(Path(__file__));r['hashes']['bound']=sha256(HERE/'bound.json');r['hashes']['full_curve_binary']=sha256(OUT/'full_curve');r['conclusion']='Bounded local degree7 Taylor candidate passes measured primitive/wholecurve/fullwrapper checks; unguarded extrapolation fails. Narrow normalized interval preserves higher-drive stdtanh cost, so CPU benefit uncertain.';r['limits'].append('Only normalizedargumentabs<=.25 uses polynomial; demanding highdrive falls backtostdtanh, so cannot infer substantial nonlinearCPUgain. Floatbound assumptions not a universal compiler/FP-mode proof.');write_json(HERE/'result.json',r)
(HERE/'dsp-lab.patch').write_text(''.join(''.join(difflib.unified_diff([],f.read_text().splitlines(True),fromfile='/dev/null',tofile='b/'+str(f.relative_to(shared)))) for f in [inc/'runtime_tanh_taylor.hpp',shared/'docs/api/runtime_tanh_taylor.md',shared/'tests/cpp/rational.cpp',test]))
print(json.dumps(bound))
