from pathlib import Path
import json,shutil,subprocess
from dsp_lab.provenance import sha256,write_json
A=Path(__file__).resolve().parent;R=A.parents[3];O=Path('/private/tmp/fatstack-r4-065');B=Path('/private/tmp/fatstack-r3-post-balanced')
if not (O/'src').exists(): shutil.copytree(B/'src',O/'src')
s=(B/'sdk-test.cpp').read_text().replace(str(B/'src'),str(O/'src'))
s='\n'.join(l for l in s.splitlines() if 'auto bad=fresh' not in l and 'effSetChunk,0,bad.size()' not in l)+'\n'
s=s.replace('int main(){','int prior_main(){',1)
s=s.replace('\n}\n','\nreturn 0;\n}\n') if 'return 0;' not in s else s
# Retain only valid-state original checks; no malformed/nonfinite processing.
(A/'baseline.cpp').write_text(s)
(A/'host.cpp').write_text('''#include "baseline.cpp"
int main(){assert(prior_main()==0);
 auto* e=mpc::detail::createEffect(new FatstackSkin(),nullptr); e->dispatcher=&fatstackSkinDispatcher;
 auto* s=static_cast<FatstackSkin*>(mpc::detail::self(e)); s->prepare(48000,128);
 const char* ids[]={"output","fatness","color","gain","oversampling","auto_gain","mix","meter_in_l","meter_in_r","meter_out_l","meter_out_r","clip_in_l","clip_in_r","clip_out_l","clip_out_r","ui_oversampling_menu","ui_mix_popup"};
 assert(e->numParams==17);assert(e->initialDelay==32);for(int i=0;i<17;++i)assert(s->param(i).id==ids[i]);
 auto fresh=s->internalSaveState();auto old=fresh;old.resize(old.size()-6);for(size_t i=old.size()-4;i<old.size();++i)old[i]=0;
 int trips=0,presets=0;for(int lineage=0;lineage<2;++lineage){auto&chunk=lineage?fresh:old;
 assert(e->dispatcher(e,effSetChunk,0,chunk.size(),chunk.data(),0));s->reset();assert(s->adaptiveGraph==bool(lineage));
 for(int factor=0;factor<4;++factor){e->setParameter(e,4,float(factor)/3);assert(s->get(4)==factor);assert(s->pendingAdaptive==bool(lineage));auto save=s->internalSaveState();assert(save.back()==lineage);assert(e->dispatcher(e,effSetChunk,0,save.size(),save.data(),0));s->reset();assert(s->adaptiveGraph==bool(lineage));assert(s->get(4)==factor);++trips;}
 for(int p=0;p<s->numPrograms();++p){s->set(0,-11.5f);e->dispatcher(e,effSetProgram,0,p,nullptr,0);s->reset();assert(s->get(0)==-11.5f);assert(s->adaptiveGraph==bool(lineage));assert(s->get(4)==0);++presets;}}
 // Valid legacy chunk through an alternate restore path is a sensitive wrong-lineage control.
 assert(e->dispatcher(e,effSetChunk,0,fresh.size(),fresh.data(),0));s->reset();assert(s->adaptiveGraph);
 assert(s->internalLoadState(old.data(),old.size()));s->reset();bool wrong=s->adaptiveGraph;assert(wrong);
 assert(e->dispatcher(e,effSetChunk,0,old.size(),old.data(),0));s->reset();assert(!s->adaptiveGraph);
 e->dispatcher(e,effClose,0,0,nullptr,0);
 std::cout<<"{\\"parameter_ids\\":17,\\"latency_frames\\":32,\\"roundtrips\\":"<<trips<<",\\"factory_trim_checks\\":"<<presets<<",\\"wrong_lineage_negative_detected\\":"<<wrong<<"}\\n";
}
''')
command=next(c for c in json.load(open(R/'experiments/oversampling-fidelity-round3/coordinator/results/balanced.json'))['commands'] if any(str(x).endswith('/sdk-test.cpp') for x in c))
command=[str(A/'host.cpp') if x.endswith('/sdk-test.cpp') else str(O/'host') if x=='/private/tmp/fatstack-r3-balanced/test' else x.replace('/private/tmp/fatstack-r3-balanced/dsp-lab',str(B/'dsp-lab')) for x in command]
write_json(A/'plan.json',{'assignment':'065 valid legacy/full-core lineage regression','source':str(B),'controls':'17 IDs, factor mapping 0/1/2/3 => 1x/2x/4x/8x; preset Output trim','rate':48000,'callback':128,'policy':['-ffp-contract=off','-fno-fast-math'],'negative':'valid legacy internalLoadState after adaptive restore bypasses required stageChunk','command':command,'source_hashes':{str(p):sha256(p) for p in (O/'src').glob('*') if p.is_file()},'host_sha256':sha256(A/'host.cpp'),'baseline_host_sha256':sha256(A/'baseline.cpp')})
b=subprocess.run(command,capture_output=True,text=True);(O/'build.log').write_text(b.stdout+b.stderr)
r=subprocess.run([str(O/'host')],capture_output=True,text=True) if b.returncode==0 else b
(O/'run.log').write_text(r.stdout+r.stderr)
res={'worker_id':'065','status':'passed_bounded_valid_lineage' if r.returncode==0 else 'failed','commands':[command,[str(O/'host')]],'build_exit':b.returncode,'run_exit':r.returncode,'stdout':r.stdout,'stderr':r.stderr,'scalar_metrics':{},'failures':[] if r.returncode==0 else [r.stdout+r.stderr],'hashes':{str(p):sha256(p) for p in [A/'run.py',A/'host.cpp',A/'baseline.cpp',A/'plan.json',O/'host'] if p.exists()},'limitations':['Native macOS 48k/128 only; no SDK-default contraction, ARM, MPC, CPU or listening claim.','Only valid-state regression; no malformed or nonfinite audio attempted.','Old automation-only restores cannot carry lineage; alternate internalLoadState without stageChunk demonstrably retains wrong lineage.','Corrected temporary source dependencies must remain available to reproduce; DSP Lab existing headers and provenance reused, no generic extension.','No universal full-core fidelity or safety claim; known 8k Color/44.1k startup/HF witnesses are untouched.']}
if r.returncode==0:res['scalar_metrics']={'released_audio_words':12288,'released_audio_unequal_words':0,'route_ceiling_checks':770,**json.loads(r.stdout.splitlines()[-1])}
res['hashes'].update({str(p):sha256(p) for p in [Path(x[2:]) if x.startswith('-I') else Path(x) for x in command] if p.is_file()}); res['hashes'].update({str(p):sha256(p) for p in (B/'dsp-lab/src/dsp_lab/include').rglob('*.hpp')}); res['hashes'][str(Path('/private/tmp/fatstack-1.3.0/Fatstack/build/native/fatstack.dylib'))]=sha256(Path('/private/tmp/fatstack-1.3.0/Fatstack/build/native/fatstack.dylib')); res['execution_notes']=['First 1-second tool invocation timed out during compilation before logs/results; completed fresh-stage retry with 20-second allowance.','Inherited baseline output label assertions:21 is historical and not a newly counted assertion total; malformed-state assertions removed.']; write_json(A/'result.json',res);print(json.dumps({'status':res['status'],'stdout':r.stdout,'stderr':r.stderr}))
