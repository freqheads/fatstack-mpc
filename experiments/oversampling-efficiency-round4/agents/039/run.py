from pathlib import Path
import subprocess,json,hashlib
root=Path(__file__).resolve().parent
stage=Path('/private/tmp/fatstack-r4-039')
inc=stage/'dsp-lab/src/dsp_lab/include'
objects=Path('/private/tmp/fatstack-r2-023/objects')
results=[]
for policy,flags in [('contract-off',['-ffp-contract=off','-fno-fast-math']),('native-default',[])]:
 argv=['clang++','-std=c++17','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-O2',*flags,'-D__GNUC_PYTHON__','-DDISABLEFLOAT16','-DARM_MATH_NEON','-DARM_MATH_LOOPUNROLL','-I'+str(inc),'-I/private/tmp/fatstack-r2-cmsis/Include','-I/private/tmp/fatstack-r2-cmsis/PrivateInclude','-I/private/tmp/fatstack-r2-cmsis/ComputeLibrary/Include',str(stage/'probe.cpp'),*[str(objects/x) for x in ['arm_fir_f32.o','arm_fir_init_f32.o','arm_fir_decimate_f32.o','arm_fir_decimate_init_f32.o']],'-o',str(stage/policy)]
 build=subprocess.run(argv,capture_output=True,text=True)
 r={'policy':policy,'compile_argv':argv,'build_returncode':build.returncode,'diagnostics':build.stderr}
 if build.returncode==0:
  run=subprocess.run([str(stage/policy)],capture_output=True,text=True);r.update(run_returncode=run.returncode,scalars=json.loads(run.stdout),binary_sha256=hashlib.sha256((stage/policy).read_bytes()).hexdigest())
 results.append(r)
(root/'result.json').write_text(json.dumps({'worker':'039','status':'bounded-kernel-probe','source_hashes':json.loads((root/'source-lock.json').read_text()),'commands':['/private/tmp/fatstack-1.3-release-venv/bin/python /private/tmp/fatstack-r4-039/create.py','/private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-efficiency-round4/agents/039/run.py'],'results':results,'limits':['Extracted actual Path with real CMSIS up/down FIR and production guardband/clipper; no full plugin qualification.','Native-default C++ policy uses prebuilt contraction-off CMSIS objects; not a rebuilt SDK-default complete control.','No clocks, CPU claim, hardware, music or retained audio corpus.','No production edits: unconditional FIR postgain, 17 IDs, Output trim and 32-frame latency are outside this extracted path and untouched.','No opportunistic finite-history rejoin: only paired actual FIR reset re-enables sharing.','Nonfinite processing unqualified.'],'jobs_running':False},indent=2))
print(json.dumps(results,indent=2))
