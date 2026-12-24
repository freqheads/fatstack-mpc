from pathlib import Path
import json,subprocess,sys,hashlib
import numpy as np
from dsp_lab import signals
from dsp_lab.provenance import sha256,write_json
A=Path(__file__).resolve().parent;R=A.parents[3];O=Path('/private/tmp/fatstack-r2-073');O.mkdir(exist_ok=True)
sys.path.insert(0,str(R/'experiments/adaptive-oversampling'));import run_study as study
cmd=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I/Users/cnolet/Documents/New project 2/FATSTACK-build/mpc-plugin-builder-sdk/framework',str(A/'adapter.cpp'),'-o',str(O/'adapter')]
subprocess.run(cmd,check=True,capture_output=True)
t=signals.time_axis(48000,12288);v=signals.tone(t,997,.4)+signals.tone(t,20117,.12);v[:257]=0;v[-2048:]=0;x=signals.stereo(v,-v*.37).astype(np.float32);x.tofile(O/'input.bin');rows=[];commands=[cmd]
for name in ['manual','auto']:
 lib=Path('/private/tmp/fatstack-r2-002')/(name+'.dylib')
 for block in [37,511]:
  for mix,aut,trim in [(0,0,2/3),(0,1,2/3),(.37,1,.25),(1,1,.9)]:
   args=[str(O/'adapter'),str(lib),str(O/'input.bin'),str(block),'3',str(mix),str(aut),str(trim)]
   ys=[]
   for restore in [0,1]:
    c=args+[str(restore)];commands.append(c);p=subprocess.run(c,check=True,capture_output=True);ys.append(np.frombuffer(p.stdout,dtype=np.float32).reshape(-1,2))
   row={'candidate':name,'block':block,'mix_normalized':mix,'auto_gain':aut,'output_normalized':trim,'direct_vs_chunk_restored':study.score(ys[0],ys[1],48000)}
   if mix==0:
    ideal=np.zeros_like(x);ideal[32:]=x[:-32];row['dry_vs_exact32delayed_input']=study.score(ideal,ys[0],48000);row['dry_numeric_unequal_samples']=int(np.count_nonzero(ideal!=ys[0]));row['dry_signed_zero_only']=bool(np.array_equal(ideal,ys[0]) and not np.array_equal(ideal.view(np.uint32),ys[0].view(np.uint32)))
   rows.append(row)
prior2=json.loads((A.parent/'002/result.json').read_text());prior19=json.loads((A.parent/'019/result.json').read_text())
res={'worker_id':'073','question':'Residual AutoGain/Mix/Output restores and complete-record dry identity','kind':'experiment','status':'actual_native_sdk_002_measured_019_scope_gap','method':'Dlopen existing actual002manual/auto fullwrapper binaries via SDK ABI.48k stereo diagnostic12288frames includes257leadingzeros and2048tail. Direct parameters versus actual effGetChunk/effSetChunk restored instance, fresh mains reset, complete original unfitted records. Dry exact32frame ideal uses output0dB. No generic code added; DSP Lab signals/provenance/fullrecordscores reused.','commands':commands,'hashes':{'source':sha256(A/'adapter.cpp'),'recipe':sha256(A/'run.py'),'adapter_binary':sha256(O/'adapter'),'input':sha256(O/'input.bin'),'manual_binary':sha256(Path('/private/tmp/fatstack-r2-002/manual.dylib')),'auto_binary':sha256(Path('/private/tmp/fatstack-r2-002/auto.dylib')),'prior002':sha256(A.parent/'002/result.json'),'prior019':sha256(A.parent/'019/result.json')},'scalar_results':{'cases':rows,'restore_exact_cases':sum(z['direct_vs_chunk_restored']['unequal_float_words']==0 for z in rows),'dry_exact_cases':sum(z.get('dry_vs_exact32delayed_input',{}).get('unequal_float_words')==0 for z in rows),'restore_total':len(rows),'dry_total':8,'dry_numeric_exact_cases':sum(z.get('dry_numeric_unequal_samples')==0 for z in rows)},'retained_failures':{'002_conclusions':prior2['conclusions'],'019_conclusion':prior19['conclusion']},'conclusion':'16/16 actual SDK chunk restores bit-exact.8/8 dry records numerically exact delayed32frame input with AutoGain off/on;0/8 bit-exact because signed-zero polarity changes. Retain word-level failure. No repair of known high-frequency wet failures.','limits':['Native AppleARM64 actual SDK only; no MPC hardware/CPU/listening claims.','019 remains isolated clipper: no actual SDK AutoGain/Mix/Output restore test feasible without unprovided fullwrapper integration; no analytical mix substituted.','Static controls within records; no automation or repeated warm-state chunk restore acceptance.','002 intentional flat-linear target differs from original8x; existing preservation/nearNyquist missed-clipping failures remain.','Dry identity uses exact physical0dB Output viaSDK set(), avoiding normalized2/3 Float rounding;  nonunity trims assessed by direct-versus-restored comparison.']}
write_json(A/'result.json',res);print(json.dumps({k:v for k,v in res['scalar_results'].items() if k!='cases'}))
