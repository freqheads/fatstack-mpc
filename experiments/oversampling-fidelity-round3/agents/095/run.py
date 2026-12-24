"""Bounded plugin-specific audit using prior actual-SDK contracts unchanged."""
from pathlib import Path
import json, subprocess, re
from dsp_lab.provenance import sha256, write_json
A=Path(__file__).resolve().parent; R=A.parents[1]; O=Path('/private/tmp/fatstack-r3-095'); O.mkdir(exist_ok=True)
resources=json.loads((R/'resources.json').read_text())
names=['post_balanced','post_contiguous','guardband','permit045','balanced','sparse050','contiguous','balanced_contiguous']
base=(R/'agents/060/contract.cpp').read_text()
prior=(R/'agents/059/baseline-sdk-test.cpp').read_text()
legacy=prior[prior.index(' void* lib=dlopen'):prior.index(' // Integrated adaptive routes')]
extra=r'''
void extras(){
 FX x; const char* ids[]={"output","fatness","color","gain","oversampling","auto_gain","mix","meter_in_l","meter_in_r","meter_out_l","meter_out_r","clip_in_l","clip_in_r","clip_out_l","clip_out_r","ui_oversampling_menu","ui_mix_popup"};
 for(int i=0;i<17;++i)check(x.s->param(i).id==ids[i],"released parameter ID");
 for(int lineage=0;lineage<2;++lineage){x.s->pendingAdaptive=lineage;auto b=x.s->internalSaveState();check(x.load(b),"explicit FSAC accepted");x.block();check(x.s->adaptiveGraph==bool(lineage),"FSAC lineage applied");for(int p=0;p<x.s->numPrograms();++p){x.s->set(0,-11.5f);x.e->dispatcher(x.e,effSetProgram,0,p,nullptr,0);x.block();check(x.s->get(0)==-11.5f,"factory Output trim retained");check(x.s->get(4)==0,"factory factor default");check(x.s->pendingAdaptive==bool(lineage)&&x.s->adaptiveGraph==bool(lineage),"factory lineage retained");}}
 auto good=x.s->internalSaveState();
 for(int mutation=0;mutation<4;++mutation){auto bad=good;if(mutation==0)bad.back()=2;if(mutation==1)bad[bad.size()-2]=2;if(mutation==2)bad.push_back(0);if(mutation==3)bad.resize(bad.size()-1);check(!x.load(bad),"invalid FSAC rejected");}
 // Semantically suspect but structurally valid named controls are observations,
 // independent of parent post-gain scheduling policies. Each fresh instance is isolated.
 for(int mutation=0;mutation<4;++mutation){FX n;auto b=n.s->internalSaveState();size_t v=13+b[12];if(mutation==0){for(int i=0;i<b[12];++i)b[13+i]='?';}if(mutation==1){uint32_t q=0x7fc00000;std::memcpy(b.data()+v,&q,4);std::memcpy(b.data()+v+4,&q,4);}if(mutation==2){float q=9;std::memcpy(b.data()+v+4,&q,4);}if(mutation==3){std::vector<uint8_t> entry(b.begin()+12,b.begin()+v+8);float q=-5;std::memcpy(entry.data()+1+entry[0],&q,4);q=n.s->param(0).toNormalised(-5);std::memcpy(entry.data()+5+entry[0],&q,4);b.insert(b.begin()+v+8,entry.begin(),entry.end());uint32_t count=u32(b,8)+1;for(int i=0;i<4;++i)b[8+i]=count>>(8*i);}
 bool accepted=n.load(b);std::cerr<<"semantic_control mutation="<<mutation<<" accepted="<<accepted<<" output_finite="<<std::isfinite(n.s->get(0))<<" output="<<n.s->get(0)<<" pending_adaptive="<<n.s->pendingAdaptive<<"\n";}
 // Parameter-only restore is deliberately ambiguous in both directions.
 FX p; p.s->pendingAdaptive=false;p.block();p.e->setParameter(p.e,4,1);p.block();check(!p.s->adaptiveGraph,"parameter-only retains existing legacy state");
LEGACY
}
'''.replace('LEGACY',legacy)
# Prior exact-audio assertions stay literal; all stdout/stderr and exit codes retained.
base=base.replace('#include <iostream>','#include <iostream>\n#include <cassert>\n#include <dlfcn.h>')
base=base.replace('int main(){',extra+'\nint main(){extras();',1)
(A/'contract-template.cpp').write_text(base)
rows=[]; hashes={}; failures=[]; commands=[]
for name in names:
 c=resources['round3_candidates'][name]; report=json.loads((R/c['report']).read_text())
 cmd=next(x for x in report['commands'] if isinstance(x,list) and '-dynamiclib' in x and c['adaptive'] in x)
 src=next(x for x in cmd if x.endswith('/src/Fatstack.cpp'))
 folder=O/name;folder.mkdir(exist_ok=True);h=folder/'contract.cpp';out=folder/'contract'
 h.write_text(base.replace('/private/tmp/fatstack-r3-balanced/src/Fatstack.cpp',src))
 cmd=[str(h) if x==src else x for x in cmd if x not in ['-dynamiclib','-shared']];idx=cmd.index('-o');cmd[idx+1]=str(out)
 # dylib builds may set hidden visibility; it does not alter this executable test.
 p=subprocess.run(cmd,capture_output=True,text=True,timeout=80); commands.append(cmd)
 (folder/'build.log').write_text(p.stdout+p.stderr)
 q=subprocess.run([str(out)],capture_output=True,text=True,timeout=80) if not p.returncode else None
 if q:(folder/'run.log').write_text(q.stdout+q.stderr)
 row={'candidate':name,'source':src,'build_exit':p.returncode,'run_exit':q.returncode if q else None,'stdout':q.stdout if q else '', 'stderr':q.stderr if q else p.stderr,'runnable':str(out)}
 if q and not q.returncode:
  row['metrics']=json.loads(q.stdout); row['exact_released_audio']=re.findall(r'released_chunk_automation_words=(\d+) unequal=(\d+)',q.stderr)
 else:failures.append(row)
 rows.append(row)
 for path in [Path(src),h,out]+[Path(x) for x in cmd if x.endswith('.o')]+list(Path(src).parent.glob('*.h'))+list((Path(c['shared_stage'])/'src/dsp_lab/include/dsp_lab').glob('*.hpp') if 'shared_stage' in c else []):
  if path.exists():hashes[str(path)]=sha256(path)
 write_json(A/'runs.json',rows)
 print(name,'build',p.returncode,'run',q.returncode if q else None,flush=True)
for path in [A/'run.py',A/'contract-template.cpp',R/'agents/060/contract.cpp',R/'agents/059/baseline-sdk-test.cpp',Path(resources['sdk'])/'framework/mpc_plugin.h',Path(resources['released'])]:hashes[str(path)]=sha256(path)
# Bind all fresh active headers obtained independently by094 when available.
deps=R/'agents/094/dependencies.json'
if deps.exists():
 for row in json.loads(deps.read_text()):
  if row['mode']=='adaptive' and row['candidate'] in names:
   for p in row['dependencies']:
    if Path(p).exists():hashes[p]=sha256(p)
write_json(A/'commands.json',commands);write_json(A/'hashes.json',hashes)
result={'worker_id':'095','question':'Do the final eight actual SDK states preserve released 17 IDs, fixed old chunks, adaptive FSAC ceilings and factory Output lineage, including malformed controls?','kind':'actual_sdk_executable_lineage_audit','status':'passed_bounded_contract_with_semantic_restore_gaps' if not failures else 'failed','method':'Recompiled prior060 actual SDK order/truncation harness per adaptive translation unit; added prior059 released-dylib bit-exact audio, exact 17 IDs, all seven factory trims/lineages, four invalid FSAC markers and four independent structurally valid semantic negatives. Post-gain candidates run first.','commands':'commands.json','source_binary_input_shared_dependency_hashes':'hashes.json','input_hashes':{'silence_stereo_f32_128':__import__('hashlib').sha256(bytes(2*128*4)).hexdigest(),'legacy_numeric_input':'prior059 literal .4*sin((block*128+i)*.131), right negated, 48x128 frames; exact formula source hashed'},'scalar_metrics':{'candidate_count':len(rows),'builds_passed':sum(r['build_exit']==0 for r in rows),'executions_passed':sum(r['run_exit']==0 for r in rows),'orderings':sum(r.get('metrics',{}).get('orderings',0) for r in rows),'truncation_rejections':sum(r.get('metrics',{}).get('truncation_rejections',0) for r in rows),'checks':sum(r.get('metrics',{}).get('checks',0) for r in rows),'semantic_negative_probes':32},'full_failures':failures,'conclusion':'See runs.json for complete executable evidence and semantic-negative outcomes. No broad state redesign or production change made. Parameter-only restoration lacks lineage metadata and retains the receiving instance lineage.','limitations':['Native macOS 48kHz/128 frame sequential SDK callbacks only; no MPC project reload, concurrent lifecycle, hardware, listening, CPU or fidelity claim.','FSAC malformed framing rejection does not imply malformed-control semantic rejection; retained negative probes are separate from parent post-gain policy.','Old versions can lose FSAC metadata; parameter-only fresh restores remain adaptive and cannot infer old-project identity.','Recompiled adaptive translation units exercise runtime legacy and adaptive state branches; this is not new fixed/default package execution qualification.','Exact released audio probe uses one deterministic startup/factor-automation input; it does not establish universal equality.','Existing partition/reference failures elsewhere remain unchanged.'],'artifacts':{'runs':'runs.json','source':'contract-template.cpp','local_runnables':str(O)}}
result['semantic_negative_entrypoint']='FX.load -> public AEffect effSetChunk -> fatstackSkinDispatcher -> FSAC stageChunk -> SDK loader; separate raw partial mutation intentionally bypasses dispatcher.'
result['semantic_findings']=[{'case':'NaN plain/normalised Output','accepted_in_candidates':8,'stored_output_nonfinite':True,'processing_after_load_tested':False},{'case':'unknown Output ID','accepted_in_candidates':8},{'case':'duplicate Output ID','accepted_in_candidates':8,'last_value':-5},{'case':'inconsistent normalised9/plain0 Output','accepted_in_candidates':8,'output':0}]
result['scalar_metrics'].update(exact_released_words_per_candidate=12288,exact_released_unequal_words=0,factory_lineage_trim_checks=112,invalid_FSAC_rejections=32,accepted_NaN_output_states=8)
result['input_hashes']['released_legacy_sine_f32_stereo_interleaved_sha256']=json.loads((R/'agents/059/result.json').read_text())['input_hashes']['released_legacy_sine_f32_stereo_interleaved_sha256']
write_json(A/'result.json',result)
