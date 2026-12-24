# Post-output diagnostic only; original frozen criteria and failures unchanged.
from pathlib import Path
import json,numpy as np
from scipy.signal import freqz
from dsp_lab.provenance import sha256,write_json
A=Path(__file__).resolve().parent;d=json.loads((A/'result.json').read_text());header=Path('/private/tmp/fatstack-r3-guardband/src/GuardbandCoefficients.h').read_text();body=header.split('prototype={')[1].split('};')[0];h=np.array([float.fromhex(s.strip().rstrip('f'))for s in body.split(',')if s.strip()],dtype='f4');rows=[]
for rate in d['method']['rates']:
 for F in [2,4,8]:
  hh=h[::8//F].astype(float)*(8//F);nf=np.unique(np.r_[np.linspace(0,.5,8193),20/48, np.array([18500,19000,19500,20000,21000,21900])/rate]);nf=nf[(nf>=0)&(nf<=.5)];H=np.zeros(len(nf),dtype=complex)
  for k in range(F):
   _,v=freqz(hh,worN=2*np.pi*(nf+k)/F);H+=v*v
  mag=20*np.log10(np.maximum(abs(H),1e-30));phase=np.angle(H*np.exp(2j*np.pi*nf*32));m=nf<=20/48
  rows.append({'rate':rate,'factor':F,'paired_fir_pass_max_abs_db':float(abs(mag[m]).max()),'phase_after_analytic32_max_rad':float(abs(phase[m]).max()),'gain_at_20k_db':float(np.interp(20000/rate,nf,mag))if rate>40000 else None,'pass_under_original001db_hypothesis':bool(abs(mag[m]).max()<=.01),'interpretation':'Exact linear multirate up/down recipe response from frozen Float32 taps using Float64 frequency arithmetic; no actual Float accumulation equivalence claim.'})
d['post_output_diagnostic']={'chronology':'Added after original outputs to distinguish paired FIR response from startup/timevarying plugin control response; original criteria and all30declared and14supplemental failures retained.','method':'Exact multirate transfer sum_k H((w+2*pi*k)/factor)^2, unit32base frame delay; interpolationfactor cancels decimationfactor.','rows':rows,'script_sha256':sha256(Path(__file__))}
d['limitations'].append('Complete-startup plugin impulse spectral ratio includes changing startup controls and is not a stationary LTI response. Secondary finite-window tone projection has leakage; exact paired FIR diagnostic corroborates highband attenuation without fitting.')
d['conclusion']='Fixed normalized20/48 pass edge becomes18.375kHz at44.1k. All14supplemental physical18.5..Nyquist/fullband objectives fail; fixed andadaptive match these measured outputs. Original0.01dB paired flatness hypothesis also fails: individual FIR ripple approximately0.0092dB compounds to approximately0.0184dB. All30startup plugin spectral-domain failures retained, including startup/control effects. Reference actual impulse is within0.00170dB through0.45fs with128sample analytic delay, but paired response is about-12.05dB at.49fs and-37.37dB atNyquist; it is not fullband flat or fullchain oracle.'
write_json(A/'result.json',d)
print(rows[:3])
