from pathlib import Path
import subprocess,hashlib,json
out=Path(__file__).resolve().parent;stage=Path('/private/tmp/fatstack-r4-057');cms=Path('/Users/cnolet/Documents/New project 2/fatstack-cmsis-study/CMSIS-DSP')
base=['clang++','-std=c++17','-O2','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-D__GNUC_PYTHON__','-DDISABLEFLOAT16','-DARM_MATH_NEON','-DARM_MATH_LOOPUNROLL','-I'+str(stage/'dsp-lab/src/dsp_lab/include'),'-I'+str(stage),'-I'+str(cms/'Include'),'-I'+str(cms/'PrivateInclude'),'-I'+str(cms/'ComputeLibrary/Include'),str(out/'probe.cpp')]
objs=[]
for d,suff in [('/private/tmp/fatstack-r2-023/objects','f32'),('/private/tmp/fatstack-1.3.0/Fatstack/cmsis-objects/native','f64')]:
 for n in ['arm_fir','arm_fir_init','arm_fir_decimate','arm_fir_decimate_init']:objs.append(str(Path(d)/(n+'_'+suff+'.o')))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
inputs=[out/'probe.cpp',out/'run.py',out/'dsp-lab.patch',stage/'GuardbandCoefficients.h']+[stage/'dsp-lab/src/dsp_lab/include/dsp_lab'/n for n in ['runtime_cmsis_fir_f32.hpp','runtime_cmsis_fir.hpp']]+[Path(o) for o in objs]
lock={str(p):sha(p) for p in inputs};(out/'LOCK.json').write_text(json.dumps({'inputs':lock,'plan':'finite FIR canonical +0 live-history sufficient certificate; 12 actual CMSIS cases each policy; impulse drain negatives and resume; no CPU clocks'},indent=2))
records=[];commands=[]
for policy,flags in [('contract-off',['-ffp-contract=off']),('sdkdefault',[])]:
 argv=base+flags+objs+['-o',str(stage/policy)];p=subprocess.run(argv,capture_output=True,text=True);commands.append({'argv':argv,'exit':p.returncode,'stderr':p.stderr});p.check_returncode()
 p=subprocess.run([str(stage/policy)],capture_output=True,text=True);commands.append({'argv':[str(stage/policy)],'exit':p.returncode,'stderr':p.stderr});p.check_returncode()
 rows=[json.loads(x) for x in p.stdout.splitlines()];(out/(policy+'.json')).write_text(json.dumps(rows,indent=2));records.append({'policy':policy,'binary_sha256':sha(stage/policy),'cases':rows})
fail=[]
for r in records:
 for c in r['cases']:
  for k in ['reset','impulse_rejected','drained','signed_zero_rejected','subnormal_rejected','nan_rejected','inf_rejected','reset_recovers','nonfinite_coeff_rejected']:
   if not c[k]:fail.append([r['policy'],c['type'],c['factor'],c['stride'],k])
  if c['future_and_resume_unequal'] or c['drain_blocks']>c['drain_bound_blocks'] or c['positive_zero_outputs']!=70 or c['zero_input_tail_peak']<=0:fail.append(['numeric',c])
(out/'commands.json').write_text(json.dumps(commands,indent=2))
(out/'result.json').write_text(json.dumps({'worker':'057','status':'complete','actual_cmsis':True,'cases':24,'failures':fail,'records':records,'lock_sha256':sha(out/'LOCK.json'),'limits':['No full-plugin silence certificate: upstream IIR Color can remain nonzero under external silence.','No factor handover, CPU, hardware/ARM execution or listening claim.','Probe is CMSIS FIR/decimator with production sound-specific coefficients, not complete limiter island.','Nearest rounding; other FP environments unqualified. Conservative signed-zero rejection.','Private DSP Lab extension only; no production/shared edits.']},indent=2));print(json.dumps({'cases':24,'failures':fail}))
