from pathlib import Path
import ctypes,subprocess,sys,json,difflib,hashlib
import numpy as np
from dsp_lab import signals
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256,write_json
A=Path(__file__).resolve().parent;R=A.parents[3];P=Path('/private/tmp/fatstack-r2-030');S=P/'dsp-lab';H=S/'src/dsp_lab/include/dsp_lab/allpass_halfband.hpp';H.parent.mkdir(parents=True,exist_ok=True)
write_json(A/'PLAN.json',{'target':'Intentional IIR redesign: low alias with allpass near-unity passband. Cannot assume fixed broadband32-frame delay or unchanged dry/wet phase. Padding fixed BEFORE render from DC analytic delay; no fitted alignment.','coefficients':[[.036681502163648,.274631759379454,.561098969787919],[.136547624631957,.423138617436566,.677540049974162]],'rate':48000,'factors':[2,4],'knee':.7,'records':'8192 complete startup+tail mono duplicated stereo; independent003long reference128; all preservation failures retained'})
H.write_text('''#pragma once
#include <array>
#include <cstddef>
namespace dsp_lab::runtime {
template<std::size_t N> struct AllpassCascadeF32 {
 std::array<float,N> a{},x{},y{};
 void reset() noexcept {x.fill(0);y.fill(0);}
 float process(float v) noexcept {for(std::size_t k=0;k<N;++k){float o=a[k]*v+x[k]-a[k]*y[k];x[k]=v;y[k]=o;v=o;}return v;}
};
template<std::size_t N> struct HalfbandAllpassF32 {
 AllpassCascadeF32<N> even,odd;float oddDelay=0;
 void reset() noexcept {even.reset();odd.reset();oddDelay=0;}
 void interpolate(float x,float* out) noexcept {out[0]=even.process(x);out[1]=odd.process(x);}
 float decimate(const float* in) noexcept {float a=even.process(in[0]),b=odd.process(oddDelay);oddDelay=in[1];return .5f*(a+b);}
};
}
''')
D=S/'docs/api/allpass_halfband.md';D.parent.mkdir(parents=True,exist_ok=True);D.write_text('''# Allpass halfband proposal\nExplicit Float coefficient cascades; a[] must satisfy abs(a)<1 and all values finite. AllpassCascadeF32::process(float) owns x/y history and reset() zeros it. HalfbandAllpassF32 interpolation writes two floats, decimation reads two and returns one; non-null/disjoint buffers required. Configuration is caller assignment outside processing. No allocations/exceptions/checks in processing. Scalar ordered multiply/add with caller FP policy. No fixed group-delay guarantee: frequency-dependent IIR phase and infinite settling tail. Coefficients/design/chain/padding remain consumer policy. Example: HalfbandAllpassF32<1> h; h.even.a={.2f}; h.odd.a={.7f}; float out[2]; h.interpolate(.1f,out). Not production or package qualified.\n''')
T=S/'tests/cpp/allpass_halfband.cpp';T.parent.mkdir(parents=True,exist_ok=True);T.write_text("""#include <dsp_lab/allpass_halfband.hpp>
#include <cassert>
#include <cmath>
int main(){for(int pass=0;pass<20;++pass){dsp_lab::runtime::HalfbandAllpassF32<3>a,b;a.even.a=b.even.a={.1f,.3f,.6f};a.odd.a=b.odd.a={.2f,.4f,.8f};float x[2],y[2];for(int k=0;k<4096;++k){float v=std::sin(float(k*.19));a.interpolate(v,x);b.interpolate(v,y);assert(x[0]==y[0]&&x[1]==y[1]);assert(std::isfinite(a.decimate(x)));assert(std::isfinite(b.decimate(y)));}a.reset();b.reset();for(int k=0;k<100;++k){a.interpolate(.1f,x);b.interpolate(.1f,y);assert(x[0]==y[0]&&x[1]==y[1]);}}}
""")
patch=''
for f in [H,D,T]:patch+=''.join(difflib.unified_diff([],f.read_text().splitlines(True),fromfile='/dev/null',tofile='b/'+str(f.relative_to(S))))
(A/'dsp-lab.patch').write_text(patch)
c0=np.array([.036681502163648,.274631759379454,.561098969787919]);c1=np.array([.136547624631957,.423138617436566,.677540049974162]);dc=float(np.sum((1-c0)/(1+c0))+np.sum((1-c1)/(1+c1))+.5)
pads={2:round(32-dc),4:round(32-dc*1.5)}
cpp='''#include <dsp_lab/allpass_halfband.hpp>
#include <dsp_lab/runtime_dynamics.hpp>
#include <array>
#include <vector>
#include <cassert>
#include <cmath>
using B=dsp_lab::runtime::HalfbandAllpassF32<3>;
B make(){B h;h.even.a={.036681502163648f,.274631759379454f,.561098969787919f};h.odd.a={.136547624631957f,.423138617436566f,.677540049974162f};return h;}
extern "C" void render(const float*x,float*y,int n,int factor,int pad,float knee){B u1=make(),u2=make(),d1=make(),d2=make();std::vector<float> delay(pad,0);int pos=0;for(int k=0;k<n;++k){float a[2],b[4],c[2];u1.interpolate(x[k],a);float v;if(factor==4){u2.interpolate(a[0],b);u2.interpolate(a[1],b+2);for(auto&t:b)t=dsp_lab::runtime::softClip(t,knee);c[0]=d2.decimate(b);c[1]=d2.decimate(b+2);v=d1.decimate(c);}else{for(auto&t:a)t=dsp_lab::runtime::softClip(t,knee);v=d1.decimate(a);}if(pad){y[k]=delay[pos];delay[pos]=v;pos=(pos+1)%pad;}else y[k]=v;}}
extern "C" void base(const float*x,float*y,int n,float knee){for(int k=0;k<n;++k)y[k]=dsp_lab::runtime::softClip(x[k],knee);}
#ifdef CONTRACT
int main(){for(int k=0;k<20;++k){auto a=make(),b=make();float x[2],y[2];for(int i=0;i<4096;++i){float v=std::sin(float(i*.17));a.interpolate(v,x);b.interpolate(v,y);assert(x[0]==y[0]&&x[1]==y[1]);assert(std::isfinite(x[0])&&std::isfinite(x[1]));}a.reset();b=make();for(int i=0;i<128;++i){a.interpolate(.1f,x);b.interpolate(.1f,y);assert(x[0]==y[0]&&x[1]==y[1]);}}}
#endif
'''
(A/'adapter.cpp').write_text(cpp)
flags=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(H.parents[1]),'-I'+str(get_include())];commands=[]
for mode in ['normal','sanitized']:
 cmd=flags+(['-fsanitize=address,undefined','-fno-omit-frame-pointer'] if mode=='sanitized' else [])+[str(T),'-o',str(P/mode)];commands.append(cmd);subprocess.run(cmd,check=True,capture_output=True);subprocess.run([str(P/mode)],check=True,capture_output=True)
cmd=flags+['-shared','-dynamiclib',str(A/'adapter.cpp'),'-o',str(P/'allpass.dylib')];commands.append(cmd);subprocess.run(cmd,check=True,capture_output=True)
lib=ctypes.CDLL(str(P/'allpass.dylib'));f32=np.ctypeslib.ndpointer(np.float32,flags='C_CONTIGUOUS');f64=np.ctypeslib.ndpointer(np.float64,flags='C_CONTIGUOUS');lib.render.argtypes=[f32,f32,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_float];lib.base.argtypes=[f32,f32,ctypes.c_int,ctypes.c_float]
ref=ctypes.CDLL('/private/tmp/fatstack-r2-003/reference.dylib');ref.reference.argtypes=[f64,f32,f64,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_double]
sys.path.insert(0,str(R/'experiments/adaptive-oversampling'));import run_study as st
n=8192;t=signals.time_axis(48000,n)
def rf(x,f,s,c):
 y=np.empty(n,np.float64);ref.reference(x.astype(np.float64),np.full(n,.7,np.float32),y,n,f,s,c);return y.astype(np.float32)
def score(a,b):return st.score(np.column_stack([a,a]),np.column_stack([b,b]),48000)
rows=[];phase=[]
for f in [2,4]:
 for name,x in [('impulse',np.r_[np.zeros(1024),.01,np.zeros(n-1025)]),('20k_linear',signals.tone(t,48000*1707/4096,.001)),('20k_hot',signals.tone(t,48000*1707/4096,1.5)),('two_tone',signals.tone(t,19000,.9)+signals.tone(t,17300,.9))]:
  x=np.asarray(x,np.float32);x[:512]=0;x[-1024:]=0;y=np.empty_like(x);base=np.empty_like(x);lib.render(x,y,n,f,pads[f],.7);lib.base(x,base,n,.7);hi=rf(x,128,128,.49);old=rf(x,f,32,.46)
  spectral={}
  if name=='20k_hot':
   yy=np.abs(np.fft.rfft(y[2048:6144].astype(np.float64)))*2/4096;rr=np.abs(np.fft.rfft(hi[2048:6144].astype(np.float64)))*2/4096;bb=np.abs(np.fft.rfft(base[2048:6144].astype(np.float64)))*2/4096;mask=np.ones(len(rr),bool);mask[[0,1707]]=False
   spectral={'scope':'Secondary stationary coherent4096 subwindow, magnitude-only nonfundamental discrepancy vs003longref; excludes DC/fundamental, not whole-record waveform score or proofofpurealiasenergy','candidate_dbfs':float(20*np.log10(max(np.linalg.norm((yy-rr)[mask])/np.sqrt(2),1e-15))),'base1_dbfs':float(20*np.log10(max(np.linalg.norm((bb-rr)[mask])/np.sqrt(2),1e-15)))}
  np.savez(P/(str(f)+'-'+name+'.npz'),input=x,candidate=y,reference128=hi,old_samefactor=old,base1=base)
  rows.append({'raw_record_sha256':sha256(P/(str(f)+'-'+name+'.npz')),'secondary_spectral':spectral,'factor':f,'name':name,'input_sha256':hashlib.sha256(x.tobytes()).hexdigest(),'old_preservation':score(old,y),'long_ref_analytical96pad':score(np.pad(hi,(0,96)),np.pad(y,(96,0))),'raw1_vs_long_analytical128pad':score(np.pad(hi,(0,128)),np.pad(base,(128,0))),'impulse_peak_frame':int(np.argmax(abs(y))) if name=='impulse' else None,'candidate_peak':float(np.max(abs(y)))})
 for hz in [1000,6000,10000,18000,20000,22500]:
  x=signals.tone(t,hz,.001).astype(np.float32);y=np.empty_like(x);lib.render(x,y,n,f,pads[f],.7);z=np.exp(-2j*np.pi*hz*(np.arange(n)-32)/48000);q=slice(2048,6144);transfer=np.mean(y[q]*z[q])/np.mean(x[q]*z[q])*np.exp(2j*np.pi*hz*32/48000);drywet=.5*(1+transfer)
  phase.append({'factor':f,'hz':hz,'wet_gain_db':float(20*np.log10(abs(transfer))),'phase_vs_delay32_radians':float(np.angle(transfer)),'mix50_gain_db':float(20*np.log10(abs(drywet)))})
result={'worker_id':'030','question':'IIR allpass halfband2/4 alias and phase behavior','kind':'experiment','status':'isolated_native_redesign_tested_rejected_fixed_latency_target','method':'Declared IIR redesign before render. Three first-order Float allpasses per polyphase branch, cascaded2x for4x; actual productionFloatsoftClip. Integer pad chosen analytically from DC delay, NOT fitted. Complete8192 records include startup/tails; duplicated mono not stereo independence. Original samefactor preservation retained.003long128 reference compared with declared96pad; this does not remove frequency-dependent phase.','commands':commands+['/private/tmp/fatstack-1.3-release-venv/bin/python '+str(A/'run.py')],'hashes':{'plan':sha256(A/'PLAN.json'),'source':sha256(A/'adapter.cpp'),'shared_header':sha256(H),'recipe':sha256(A/'run.py'),'patch':sha256(A/'dsp-lab.patch'),'binary':sha256(P/'allpass.dylib')},'scalar_results':{'dc_roundtrip_delay_unpadded_2x':dc,'integer_padding':pads,'dc_delay_with_padding':{f:pads[f]+dc*(1 if f==2 else 1.5) for f in [2,4]},'preservation_passes':sum(r['old_preservation']['screen_pass'] for r in rows),'records':rows,'linear_phase_drywet':phase,'contracts':'20 deterministicstate/reset/finite cohorts4096samples each; normal+ASANUBSAN'},'candidate_path':str(P/'allpass.dylib'),'conclusion':'Fixed integer padding cannot restore linear phase or broadband32-frame group delay; the complete records and dry/wet phase measurements reject neutral replacement. Some alias/fidelity metrics may improve versus1x but phase changes remain. No promotion.','limits':['Isolated nativeAppleARM64clipper, NOTwholeSDKwrapper/control/state/ceiling integration.','NoCPUtimings/operationcount extrapolation/MPC/listening claim.','Genericallpass primitive proposal has bounded contracts only, not published suite/package qualification.','003constantknee reference has finitefilter limits; upstreamcompressor absent.','No independentphase fitting or gain normalization; analyticalpadding declared; nominalDCdelay itself notexact32.']}
write_json(A/'result.json',result);print(json.dumps({'passes':result['scalar_results']['preservation_passes'],'dc_delay':result['scalar_results']['dc_delay_with_padding'],'phase':phase,'quality':[{'f':r['factor'],'name':r['name'],'candidate_rms':r['long_ref_analytical96pad']['residual_rms_dbfs'],'base_rms':r['raw1_vs_long_analytical128pad']['residual_rms_dbfs'],'peakframe':r['impulse_peak_frame']} for r in rows]}))
