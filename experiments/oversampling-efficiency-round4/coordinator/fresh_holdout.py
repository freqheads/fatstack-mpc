"""Frozen final Fatstack holdout:1152primary outputs plus48declared release anchors."""
from pathlib import Path
from dsp_lab.provenance import sha256,write_json,toolchain
from dsp_lab.workspace import audio_workspace
import importlib.util,sys,json,datetime,hashlib,subprocess
import numpy as np
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];REPORT=HERE/'results/fresh-holdout.json';LOCK=HERE/'final-source-lock.json';PLAN=HERE/'final-evaluation-plan.json'
assert not REPORT.exists() and not LOCK.exists() and not PLAN.exists(),'Existing captures/locks are immutable'
package=json.loads((HERE/'results/noise-package.json').read_text());host_report=json.loads((HERE/'results/prospective-host.json').read_text());timing_ready=json.loads((HERE/'results/final-process-readiness.json').read_text())
assert package['status']=='complete'and host_report['status']=='complete'and timing_ready['status']=='ready_from_explicit_combined_records'
host=Path('/private/tmp/fatstack-r4-prospective-host-final/host');assert sha256(host)==host_report['host_sha256']
candidates={label:{policy:Path('/private/tmp/fatstack-r4-noise-package')/('wheel-'+label+'-adaptive-'+policy+'.dylib')for policy in ['off','sdkdefault']}for label in ['long','support']}
fixed_cpu={label:{policy:Path('/private/tmp/fatstack-r4-noise-package')/('wheel-'+label+'-fixed-'+policy+'.dylib')for policy in ['off','sdkdefault']}for label in candidates}
controls={policy:Path('/private/tmp/fatstack-r4-001')/policy/'fixed.dylib'for policy in ['off','sdkdefault']};release=Path('/private/tmp/fatstack-1.3.0/Fatstack/build/native/fatstack.dylib')
recipes={};names={'059':'multitone_sparse_edges','060':'biased_hf_polarity','061':'automation_startup_tail'}
for worker,name in names.items():
 path=HERE.parent/'agents'/worker/'recipe.py';spec=importlib.util.spec_from_file_location('fatstack_input_'+worker,path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);recipes[name]=(module,path)
verified=json.loads((HERE.parent/'agents/062/result.json').read_text());expected={(r['case'],r['rate']):r['input_sha256']for r in verified['input_cases']}
# Reuse the existing captured-stderr transport from an actual private DSP Lab tree.
transport_path=Path('/private/tmp/fatstack-r3-host-errors/dsp-lab/src/dsp_lab/hosts.py');spec=importlib.util.spec_from_file_location('fatstack_diagnostic_transport',transport_path);transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport)
sys.path.insert(0,str(ROOT/'experiments/adaptive-oversampling'));import run_study as study
libraries={**{label+':'+p:v for label,d in candidates.items()for p,v in d.items()},**{'fixed_cpu:'+label+':'+p:v for label,d in fixed_cpu.items()for p,v in d.items()},**{'corrected_fixed:'+p:v for p,v in controls.items()},'released1x':release}
source_files={}
for label in candidates:
 for p in (Path('/private/tmp/fatstack-r4-transparency-holds')/label/'src').rglob('*'):
  if p.is_file():source_files[str(p)]=sha256(p)
installed=Path(package['installed_include'])
for p in installed.rglob('*.hpp'):source_files[str(p)]=sha256(p)
sdk=Path('/Users/cnolet/Documents/New project 2/FATSTACK-build/mpc-plugin-builder-sdk')
for p in (sdk/'framework').rglob('*'):
 if p.is_file()and p.suffix in ['.h','.hpp','.cpp']:source_files[str(p)]=sha256(p)
objects={}
for record in package['commands']:
 for value in record['command']:
  if value.endswith('.o')and Path(value).is_file():objects[value]=sha256(value)
lock={'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'stage':'After completed source/wheel builds and regressions, before any final fresh outputs or CPU clocks; not a retroactive pre-build transitive freeze.','baseline_commit':'180d1cca7fcc454ef07cc7e8c1f64539f8f36bc9','candidates':{n:{p:{'path':str(v),'sha256':sha256(v),'mode':'adaptive'}for p,v in d.items()}for n,d in candidates.items()},'fixed_cpu_controls':{n:{p:{'path':str(v),'sha256':sha256(v)}for p,v in d.items()}for n,d in fixed_cpu.items()},'fresh_control':{p:{'path':str(v),'sha256':sha256(v),'mode':'fixed limiter island'}for p,v in controls.items()},'release_anchor':{'path':str(release),'sha256':sha256(release),'mode':'released1x only'},'source_header_hashes':source_files,'vendor_objects':objects,'vendor_policy':'Existing eight objects unchanged; SDK-default wrapper policy does not qualify a whole default-built vendor stack.','hosts':{'fresh':{'path':str(host),'sha256':sha256(host),'source_sha256':sha256(HERE/'prospective_host.cpp')},'supplemental_cpu':timing_ready['host']},'input_recipe_hashes':{n:sha256(p)for n,(m,p)in recipes.items()},'input_hashes':{str(k):v for k,v in expected.items()},'evidence_hashes':{str(p.relative_to(HERE)):sha256(p)for p in [HERE/'results/noise-holds.json',HERE/'results/noise-package.json',HERE/'results/noise-handover.json',HERE/'results/prospective-host.json',HERE/'results/final-process-readiness.json',HERE/'results/final-process-negatives.json']},'score_source_sha256':sha256(ROOT/'experiments/adaptive-oversampling/run_study.py'),'transport':{'path':str(transport_path),'sha256':sha256(transport_path),'scope':'Private DSP Lab Python diagnostics, separate from generic runtime wheel closure.'},'python_infrastructure':toolchain(),'no_cpu_protocol_in_source_lock':True,'limits':['Public consumer pin unchanged; candidate generic headers are an unpublished private package.','SDK rate readback is outer stored rate/maxblock, not proof of every internal processing clock.','Candidate gates are empirical engineering preservation screens, not hearing acceptance or a qualified full-chain high-rate oracle.']};write_json(LOCK,lock)
plan={'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'source_lock_sha256':sha256(LOCK),'recipe_sha256':sha256(Path(__file__)),'base_cells':192,'rates':[8000,44100,48000,96000],'callbacks':[1,37,128,511],'ceilings':[1,2,4,8],'profiles':list(recipes),'policies':['off','sdkdefault'],'candidate_modes':{'long':'adaptive','support':'adaptive','corrected_control':'fixed'},'primary_outputs':1152,'release_anchor_supplement':{'outputs':48,'purpose':'One actual released1x per profile/rate/callback, reused across policies/factors; no additional candidate or higher-quality reference claim.'},'total_outputs':1200,'controls':{'Fatness':65,'Color':60,'Gain':0,'Output':0,'Mix':100,'AutoGain':False},'events':[[0,0],[37,100],[1023,0],[8191,100],[14349,60]],'event_case':'automation_startup_tail','callback_policy':'Original nominal grid union exact event samples; event before sample.','reset':'Fresh instance per complete original16397-frame stereo record; no fitted alignment/gain/delay or trimming.','score':'Unchanged study.score screen, raw words and finite counts. Candidate versus same-factor corrected fixed control; only selected1x comparisons to release are functional parity, higher-factor delta to1x is not a fidelity score.','failure_policy':'Retain every attempted record and failed/unscorable comparison; never reduce matrix or tune candidates after outputs.','retention':'One input and a few arrays in memory per cell; temporary trace workspace; scalar streams/hash only.','limits':['No full-chain reference is qualified.','48/96k normalized-frequency inputs can share bytes; no independent-realization or similarity-percentage claim.','Wrapper policies differ, vendor objects unchanged.','No CPU clocks, MPC execution or listening in this capture.']};write_json(PLAN,plan)
result={'status':'running','source_lock_sha256':sha256(LOCK),'plan_sha256':sha256(PLAN),'captures':[],'comparisons':[]};write_json(REPORT,result)
locked_binary_hash={str(v):sha256(v)for v in libraries.values()}
def capture(label,binary,x,rate,block,factor,events,work,policy):
 row={'label':label,'policy':policy,'profile':profile,'rate':rate,'block':block,'ceiling':factor,'input_sha256':hashlib.sha256(x.tobytes()).hexdigest(),'binary_sha256':locked_binary_hash[str(binary)]}
 try:
  cmd=[str(host),str(binary),str(rate),str(block),str(factor),str(int(events)),str(len(x)),str(work/'trace.json')];row['command']=cmd
  y=transport.render_float32(cmd,x,capture_stderr=True);trace=json.loads((work/'trace.json').read_text());assert trace['sdk_stored_rate']==rate and trace['sdk_max_block']==block and trace['latency']==32 and trace['frames']==len(x)
  assert [e['sample']for e in trace['events']]==([e[0]for e in plan['events']]if events else[])
  row.update(status='complete',output_sha256=hashlib.sha256(y.tobytes()).hexdigest(),finite_words=int(np.isfinite(y).sum()),nonfinite_words=int((~np.isfinite(y)).sum()),float_words=int(y.size),trace=trace)
 except Exception as e:
  stderr=getattr(e,'stderr',None);stderr=stderr.decode(errors='replace')if isinstance(stderr,bytes)else stderr
  row.update(status='failed',exception=type(e).__name__,message=str(e),stderr=stderr,stderr_unavailable_reason=None if stderr is not None else'No child stderr attached to this validation/OS exception; complete output metrics unavailable.');y=None
 result['captures'].append(row);return y
try:
 with audio_workspace()as work:
  for profile,(module,path)in recipes.items():
   for rate in plan['rates']:
    item=module.workload(rate);x,control_values=item[:2];assert x.shape==(16397,2)and x.dtype==np.dtype('<f4')and x.flags.c_contiguous
    assert hashlib.sha256(x.tobytes()).hexdigest()==expected[(profile,rate)]
    assert control_values==dict(Fatness=65,Color=60,Gain=0,Output=0,Mix=100,AutoGain=False,ceiling=[1,2,4,8]);events=profile==plan['event_case']
    if events:assert [list(v)for v in item[2]]==plan['events']
    for block in plan['callbacks']:
     anchor=capture('released1x',release,x,rate,block,1,events,work,'actual-release-policy')
     for policy in plan['policies']:
      for factor in plan['ceilings']:
       reference=capture('corrected_fixed',controls[policy],x,rate,block,factor,events,work,policy)
       for label in candidates:
        y=capture(label,candidates[label][policy],x,rate,block,factor,events,work,policy)
        row={'candidate':label,'profile':profile,'rate':rate,'block':block,'ceiling':factor,'policy':policy}
        row['matched_fixed']=study.score(reference,y,rate)if y is not None and reference is not None else{'status':'unscorable_capture_failure'}
        if factor==1:row['released1x_parity']=study.score(anchor,y,rate)if y is not None and anchor is not None else{'status':'unscorable_capture_failure'}
        result['comparisons'].append(row)
     write_json(REPORT,result)
    print(profile,rate,len(result['captures']),flush=True)
 for path,digest in locked_binary_hash.items():assert sha256(path)==digest,'Binary changed during locked capture'
 assert len(result['captures'])==1200 and len(result['comparisons'])==768
 result['summary']={'captures':1200,'capture_failures':sum(r['status']!='complete'for r in result['captures']),'candidates':{label:{'matched_fixed_cases':sum(r['candidate']==label for r in result['comparisons']),'screen_pass':sum(r['candidate']==label and r['matched_fixed'].get('screen_pass',False)for r in result['comparisons']),'word_exact':sum(r['candidate']==label and r['matched_fixed'].get('unequal_float_words',-1)==0 for r in result['comparisons']),'release1x_cases':sum(r['candidate']==label and r['ceiling']==1 for r in result['comparisons']),'release1x_exact':sum(r['candidate']==label and r.get('released1x_parity',{}).get('unequal_float_words',-1)==0 for r in result['comparisons'])}for label in candidates}};result['status']='complete'
except Exception as e:result['status']='failed';result['error']=str(e);raise
finally:write_json(REPORT,result)
print(result.get('summary'),flush=True)
