from pathlib import Path
import shutil,hashlib,json,difflib,subprocess
out=Path(__file__).resolve().parent
stage=Path('/private/tmp/fatstack-r4-040')
base=Path('/private/tmp/fatstack-r3-post-balanced/dsp-lab')
private=stage/'dsp-lab'
shutil.copytree(base,private,dirs_exist_ok=True)
inc=private/'src/dsp_lab/include/dsp_lab'
changes=[]
for name,method in [('runtime_cmsis_fir_f32.hpp','''    bool copyNegatedSignalStateFrom(const CmsisFirF32& other) noexcept {
        if(!copySignalStateFrom(other))return false;
        for(auto& value:state_)value=-value;
        return true;
    }
'''),('runtime_fir_f32.hpp','''    bool copyNegatedSignalStateFrom(const PolyphaseFirF32& other) noexcept {
        if(maximum_!=other.maximum_ || phases_.size()!=other.phases_.size())return false;
        for(std::size_t i=0;i<phases_.size();++i)if(!phases_[i].copyNegatedSignalStateFrom(other.phases_[i]))return false;
        return true;
    }
''')]:
 p=inc/name;old=p.read_text();key='    void reset() noexcept' if 'cmsis' in name else '    void reset() noexcept {for(auto& phase:phases_)'
 new=old.replace(key,method+key);p.write_text(new)
 changes.extend(difflib.unified_diff(old.splitlines(True),new.splitlines(True),fromfile='a/src/dsp_lab/include/dsp_lab/'+name,tofile='b/src/dsp_lab/include/dsp_lab/'+name))
(out/'dsp-lab-antiphase.patch').write_text(''.join(changes))
doc='''# Experimental negated signal-state transport

`CmsisFirF32::copyNegatedSignalStateFrom(const CmsisFirF32&) noexcept -> bool` checks the existing exact configuration compatibility contract, copies signal storage, then flips each float sign. No allocation, I/O, coefficient change or added latency. Source and destination must be distinct configured kernels; same-object use flips in place. Reset retains the baseline positive-zero initialization. Nonfinite state is transported without sanitization. `PolyphaseFirF32<Kernel>` delegates to this optional kernel operation; scratch is overwritten before use. Failure can partially update phases, matching existing copy behavior; callers must reset/fallback on failure. Configure/reset belong outside processing. This is a candidate operation, not a guarantee that independent negative inputs create bitwise-negated states: zero accumulation and sanitization violate that inference. Do not enable antiphase output sharing without an independent exactness certificate. Postgain remains caller-owned and must be applied independently per channel after transport. Example: `bool ok = right.copyNegatedSignalStateFrom(left);`.
'''
(private/'docs/RUNTIME_ANTIPHASE_EXPERIMENT.md').write_text(doc)
changes.extend(difflib.unified_diff([],doc.splitlines(True),fromfile='/dev/null',tofile='b/docs/RUNTIME_ANTIPHASE_EXPERIMENT.md'))
(out/'dsp-lab-antiphase.patch').write_text(''.join(changes))
shutil.copy('/private/tmp/fatstack-r3-post-balanced/src/GuardbandCoefficients.h',stage)
shutil.copy(out/'probe.cpp',stage)
cmsis=Path('/private/tmp/fatstack-r2-cmsis')
objects=list(Path('/private/tmp/fatstack-r2-023/objects').glob('*.o'))
argv=['clang++','-std=c++17','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-O2','-ffp-contract=off','-fno-fast-math','-D__GNUC_PYTHON__','-DDISABLEFLOAT16','-DARM_MATH_NEON','-DARM_MATH_LOOPUNROLL','-I'+str(inc.parent),'-I'+str(cmsis/'Include'),str(stage/'probe.cpp'),*[str(x) for x in objects],'-o',str(stage/'probe')]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
files=[out/'probe.cpp',out/'run.py',out/'dsp-lab-antiphase.patch',stage/'GuardbandCoefficients.h',*objects,*inc.glob('runtime_*fir*f32.hpp'),inc/'runtime_hermite_tanh_block.hpp',inc/'runtime_tanh_lut.hpp']
lock={'assignment':'040 antiphase sign-equivariant transport','policy':'bitwise output and continuation equality; no fitting; preserve unconditional postgain boundary','cases':{'factors':[2,4,8],'modes':['finite startup tails','signed zero','nonfinite','reset','asymmetric postgain applied separately','negative incorrect gain sharing'],'chunks':[1,37,64],'constant_and_ramped_knee':True},'sha256':{str(p):sha(p) for p in files},'argv':argv}
(out/'LOCK.json').write_text(json.dumps(lock,indent=2)+'\n')
r=subprocess.run(argv,capture_output=True,text=True);(out/'build.txt').write_text(r.stdout+r.stderr)
if r.returncode:raise SystemExit(r.returncode)
r=subprocess.run([str(stage/'probe')],capture_output=True,text=True);(out/'scalars.jsonl').write_text(r.stdout)
rows=[json.loads(x) for x in r.stdout.splitlines()]
res={'id':'040','status':'rejected','mechanism':'antiphase stereo sharing through sign-negated CMSIS FIR/polyphase state and odd softclip','reason':'see scalar witnesses; exactness required including signed zero and nonfinite handling','returncode':r.returncode,'cases':rows,'commands':[argv,[str(stage/'probe')]],'hashes':{'binary':sha(stage/'probe'),'scalars':sha(out/'scalars.jsonl'),'lock':sha(out/'LOCK.json'),'patch':sha(out/'dsp-lab-antiphase.patch')},'private_dsp_lab_tree':str(private),'no_jobs_remaining':True,'limits':['kernel-level actual CMSIS NEON object execution on native host only','not full-plugin fidelity or hardware validation','no CPU clocks or speedup claims','existing CMSIS objects use contraction-off; SDK-default policy not rebuilt','no production integration because strict gate fails']}
(out/'result.json').write_text(json.dumps(res,indent=2)+'\n')
print(json.dumps({'cases':rows[:18],'status':res['status']}))
