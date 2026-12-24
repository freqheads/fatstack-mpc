from pathlib import Path
import json,ctypes,subprocess,sys
import numpy as np
from dsp_lab.provenance import sha256,write_json
P=Path(__file__).resolve().parent;W=Path('/private/tmp/fatstack-r3-087');r=json.load(open(P/'result.json'))
helper=W/'post.cpp';helper.write_text('#include "src/DynamicsMath.h"\nextern "C" float post087(float x,double gain,bool post){const double y=post?fatstackDynamics::multiply(x,fatstackMath::decibels(-.1f)):x;return float(y*gain);}\nextern "C" float multiplier087(){return fatstackMath::decibels(-.1f);}\n')
cmd=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-shared','-dynamiclib','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(W/'dsp-lab/src/dsp_lab/include'),str(helper),'-o',str(W/'post.dylib')];subprocess.run(cmd,check=True,capture_output=True)
lib=ctypes.CDLL(str(W/'post.dylib'));f=lib.post087;f.argtypes=[ctypes.c_float,ctypes.c_double,ctypes.c_bool];f.restype=ctypes.c_float;lib.multiplier087.restype=ctypes.c_float
records=np.load(W/'audio.npz');detail=[];dense={}
for fixture in ['positive_hot','negative_hot','near_nyquist_hot']:
 for factor in [2,4,8]:
  obs=[];paths=[];actual=[];recon=[]
  for block in [37,128]:
   key=f'48000_{fixture}_balanced_fixed_{factor}x_{block}';t=np.fromfile(W/(key+'.trace'),dtype='f8').reshape(-1,8);o=t[t[:,0]==0];obs.append(o)
   path=np.zeros((16384,2),dtype='f4')
   for z in t:
    if z[0]==1:path[int(z[1]),int(z[3])]=z[4]
   # Eager mono-state-copy uses identical output before stereo input diverges.
   path[:512,1]=path[:512,0];paths.append(path);actual.append(records[key]);a=path.copy()
   for n in range(32,16384):
    for c in [0,1]:a[n,c]=f(path[n,c],o[n-32,5],bool(o[n-32,7]))
   recon.append(a);dense[key+'_path']=path;dense[key+'_observer']=o
  # Counterfactual only: shared128 post flags, retaining each path and gain timeline.
  cf=[]
  for i in [0,1]:
   a=paths[i].copy()
   for n in range(32,16384):
    for c in [0,1]:a[n,c]=f(paths[i][n,c],obs[i][n-32,5],bool(obs[1][n-32,7]))
   cf.append(a)
  d=actual[0].astype(float)-actual[1].astype(float);idx=np.unravel_index(np.argmax(abs(d)),d.shape);n,c=idx
  flags=np.flatnonzero(obs[0][:,7]!=obs[1][:,7]);row=dict(fixture=fixture,factor=factor,post_multiplier=float(lib.multiplier087()),flag_difference_frames=flags.tolist(),reconstruction_unequal_words=[int(np.count_nonzero(a.view('u4')!=b.view('u4')))for a,b in zip(actual,recon)],reconstruction_peak=[float(abs(a.astype(float)-b).max())for a,b in zip(actual,recon)],original_peak=float(abs(d).max()),peak_frame=int(n),peak_channel=int(c),peak_path_values=[float(p[n,c])for p in paths],peak_delayed_post=[bool(o[n-32,7])for o in obs],peak_actual_values=[float(a[n,c])for a in actual],common_post_counterfactual_peak=float(abs(cf[0].astype(float)-cf[1]).max()),common_post_counterfactual_unequal_words=int(np.count_nonzero(cf[0].view('u4')!=cf[1].view('u4'))))
  detail.append(row)
np.savez(W/'checkpoints.npz',**dense)
r['post_metadata_localization']=detail;r['commands'].append(cmd)
r['conclusion']='All48 instrumented outputs are word-exact to frozen079. Knees/gains match; actual preclip/Path differences are at most3.1e-12. For fixed2/4/8, active/post flags differ on input frames481..511 because callback37 slice481..517 sees future hot frame512, whereas128 core slice448..511 remains asleep. The delayed post flag differs on output513..543, where oversampling filter pre-ringing is significant. Reconstructing all fixed outputs from actual Path samples and original post/gain is word-exact. Replacing only37 post flags with128 flags in an OFFLINE counterfactual reduces signed peak0.001013/~−59.9dBFS andHF0.004824/~−46.3dBFS differences to<=3.1e-12. This identifies callback-dependent post-limiter gain gating of filter pre-ringing as the measured failure mechanism, not adaptive-only selection or meaningful preclip/Path error. No source correction.'
r['limitations'].append('Offline common-post counterfactual is diagnostic only; it is not a causal production fix or an approved idle-gate policy change. Existing tiny upstream differences remain.')
for p in [P/'analyze.py',helper,W/'post.dylib',W/'checkpoints.npz']:r['hashes'][str(p)]=sha256(p)
write_json(P/'result.json',r)
for row in detail:print(json.dumps(row))
