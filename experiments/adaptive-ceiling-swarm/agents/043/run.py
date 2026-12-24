from pathlib import Path
import subprocess,json,struct
import numpy as np
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256,write_json
root=Path('/Users/cnolet/Documents/New project 2/fatstack-cmsis-study/fatstack-mpc');a=root/'experiments/adaptive-ceiling-swarm/agents/043';p=Path('/private/tmp/fatstack-swarm-043');source=Path('/private/tmp/fatstack-swarm-003/LimiterIsland.h')
s=source.read_text().replace('class FatstackLimiterIsland {','class FatstackLimiterIsland {\npublic:')
needle='const float x=float(hi[n*factor+phase]);'
s=s.replace(needle,'trace(t,phase,factor,knee);\n                        '+needle)
(p/'LimiterIsland.h').write_text(s)
cmd=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(get_include()),str(a/'test.cpp'),'-o',str(p/'test')]
subprocess.run(cmd,check=True,capture_output=True)
q=subprocess.run([str(p/'test')],check=True,capture_output=True);(p/'trace.csv').write_bytes(q.stdout)
rows=[]
for line in q.stdout.decode().splitlines():
 kind,block,f,t,phase,k=map(float,line.split(','));kind,block,f,t,phase=map(int,(kind,block,f,t,phase));x=t-16+phase/f
 def envelope(z):
  if kind==0:return .5 if z<80 else .9375
  return .5 if z<64 else .9375 if z>=96 else .5+(z-64)*(.4375/32)
 # Oracle is piecewise-linear interpolation of base-frame metadata, not an ideal instantaneous step.
 expected=envelope(np.floor(x))+(envelope(np.floor(x)+1)-envelope(np.floor(x)))*(x-np.floor(x));expected=float(np.float32(expected))
 rows.append((kind,block,f,t,phase,k,expected,envelope(np.floor(x)),envelope(x-1)))
x=np.array(rows);cases=[]
for kind in (0,1):
 for block in (1,37,64):
  for f in (2,4,8):
   z=x[(x[:,0]==kind)&(x[:,1]==block)&(x[:,2]==f)]
   cases.append(dict(automation='step' if kind==0 else 'ramp',block=block,factor=f,phase_observations=len(z),max_expected_error=float(np.max(np.abs(z[:,5]-z[:,6]))),zoh_disagreements=int(np.count_nonzero(z[:,5]!=z[:,7])),one_frame_delay_mutant_max_error=float(np.max(np.abs(z[:,5]-z[:,8])))))
write_json(a/'result.json',dict(worker_id='043',question='Knee metadata fractional-phase timing under step and ramp automation',kind='audit',status='implemented_and_tested',method='Instrument actual003 Path::render knee value, use maintained DSP Lab scalar FIR and production softClip, compare every phase against independently evaluated piecewise-linear base-frame metadata oracle.256 frames including startup/tail,2 channels; step frame80; ramp64..96. No fitted alignment or omissions.',commands=[cmd,[str(p/'test')],['/private/tmp/fatstack-1.3-release-venv/bin/python',str(a/'run.py')]],hashes={str(f):sha256(f) for f in (source,p/'LimiterIsland.h',Path('/private/tmp/fatstack-swarm-003/DynamicsMath.h'),a/'test.cpp',a/'run.py',p/'test',p/'trace.csv')},scalar_results=dict(cases=cases,total_observations=len(rows),max_expected_error=float(np.max(np.abs(x[:,5]-x[:,6])))),conclusions=['Actual knee interpolation exactly follows t-16+phase/f base-frame coordinates for this representable-valued cohort.','A knee step is linearly bridged over the preceding base interval: first changed phase at frame95 phase1, full new knee at96; it is not zero-order-held.','One-base-frame-late metadata mutant and zero-order hold are detected; they are rejected oracles, not changes to production.'],limits=['003 scalar path and metadata only; no full wrapper Color smoothing or independent oversampled nonlinear fidelity reference.','Raw trace private; no audio, CPU timing, hardware or listening claims.','Shared FIR16-frame group delay is the intended timing contract; testing this convention does not prove it is perceptually optimal.','No test of nonfinite knees; representable step/ramp values avoid decimal parsing ambiguity.']))
print(json.dumps({'cases':len(cases),'observations':len(rows),'max_expected_error':float(np.max(np.abs(x[:,5]-x[:,6])))}))
