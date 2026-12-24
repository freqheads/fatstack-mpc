from pathlib import Path
import subprocess,sys
sys.path.insert(0,'/private/tmp/fatstack-r3-vector-hermite/dsp-lab/src')
from dsp_lab.provenance import sha256,write_json
from dsp_lab.workspace import audio_workspace
here=Path(__file__).resolve().parent
stage=Path('/private/tmp/fatstack-r3-047')
base=Path('/private/tmp/fatstack-r3-vector-hermite/dsp-lab/src/dsp_lab/include/dsp_lab/runtime_fir_f32.hpp')
commands=[]; metrics={}
for contraction in ('off','fast'):
 binary=stage/('probe-'+contraction)
 cmd=['c++','-std=c++17','-O3','-ffp-contract='+contraction,'-isysroot','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(stage/'dsp-lab/src/dsp_lab/include'),str(here/'probe.cpp'),'-o',str(binary)]
 subprocess.run(cmd,check=True);commands.append(cmd)
 with audio_workspace() as workspace:
  result=subprocess.run([str(binary)],cwd=workspace,check=True,capture_output=True,text=True)
 commands.append([str(binary)])
 import json
 metrics[contraction]=json.loads(result.stdout)
files=[here/'probe.cpp',here/'run.py',here/'runtime_stereo_fir_f32.hpp',here/'API.md',base,stage/'probe-off',stage/'probe-fast']
result={'worker_id':'047','question':'Stereo FIR coefficient-load sharing with independent channel states and explicit accumulation policy','kind':'private_generic_kernel_implementation_and_bounded_validation','status':'isolated_scalar_kernel_pass_complete_CMSIS_composition_unqualified','method':'Private DSP Lab header reuses current FirF32 validation and compares pair output word-for-word to two current FirF32 objects. Deterministic seed=42 LCG, 4 tap lengths x 4 strides x 5 block sizes, 12 blocks per configuration. Signed-zero inputs, mono/divergence/reset/tails. No fitting or trimming.','commands':commands,'hashes':{str(p):sha256(p) for p in files},'input':'Generated inline in hashed probe.cpp; deterministic seed 42, no external audio.','scalar_metrics':metrics,'full_failures':[{'phase':'initial_compile','diagnostic':'Default c++ lookup lacked C++ standard headers (algorithm not found). Explicit SDK C++ include path resolved build.'},{'phase':'requested_read','diagnostic':'round3/coordinator/NEXT_STEPS.md absent; prior round NEXT_STEPS.md read instead.'},{'phase':'complete_wrapper_qualification','diagnostic':'Not attempted: paired generic kernel explicitly preserves newest-first FirF32 policy, whereas CMSIS backend arithmetic differs. No full CMSIS/Hermite/guardband wrapper equivalence established.'}],'conclusion':'One source-level coefficient load replaces two for each tap/four stereo outputs while retaining eight accumulators. This is a scalar shared-baseline kernel candidate only; current CMSIS replacement is not qualified.','limitations':['No actual emitted load or cycle count; compiler can transform source.','No CPU timing, hearing, hardware, SDK output, whole-plugin fidelity or production readiness claim.','NaN payloads, signaling exceptions, denormals and traps unqualified.','Signed-zero input blocks covered by bitwise comparison; no exhaustive signed-zero coefficient/state combinations.','No production, dependency pin, device or shared checkout changes.'],'runnable_artifact_path':str(here/'run.py'),'private_shared_stage':str(stage/'dsp-lab')}
write_json(here/'result.json',result)
