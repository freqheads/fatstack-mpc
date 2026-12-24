from pathlib import Path
import subprocess,json,hashlib
r=Path(__file__).resolve().parent;s=Path('/private/tmp/fatstack-r4-055');out={}
for policy,flags in [('contraction_off',['-ffp-contract=off','-fno-fast-math']),('compiler_default',[])]:
 cmd=['clang++','-std=c++17','-O2','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(s/'dsp-lab/src/dsp_lab/include'),*flags,str(s/'dsp-lab/examples/runtime_hot_suspension_witness.cpp'),'-o',str(s/policy)]
 p=subprocess.run(cmd,capture_output=True,text=True);assert p.returncode==0,p.stderr
 run=subprocess.run([str(s/policy)],capture_output=True,text=True)
 out[policy]={'compile_argv':cmd,'compile_stderr':p.stderr,'run_argv':[str(s/policy)],'exit':run.returncode,'scalars':json.loads(run.stdout),'binary_sha256':hashlib.sha256((s/policy).read_bytes()).hexdigest()}
 assert run.returncode==0
json.dump(out,open(r/'runs.json','w'),indent=2)
print(json.dumps(out,indent=2))
