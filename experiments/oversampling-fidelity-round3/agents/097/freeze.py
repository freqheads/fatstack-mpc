import json,pathlib,hashlib,platform,sys,subprocess,datetime
P=pathlib.Path(__file__).resolve().parents[2]; H=P/'agents/097'
def sha(p):return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
res=json.loads((P/'resources.json').read_text()); deps=json.loads((P/'agents/094/dependencies.json').read_text()); names=['guardband','permit045','balanced','sparse050','contiguous','balanced_contiguous','post_balanced','post_contiguous']
files={};rows=[];mismatches=[]
def add(p):
 p=str(pathlib.Path(p).resolve()); files[p]=sha(p);return files[p]
for r in deps:
 if r['candidate'] not in names:continue
 c=res['round3_candidates'][r['candidate']]; report=P/c['report']; d=json.loads(report.read_text());cmd=next(x for x in d['commands'] if isinstance(x,list) and '-dynamiclib'in x and c[r['mode']] in x)
 paths={**r['dependencies'],**r['link_object_hashes'],r['binary']:r['binary_sha256']}
 for path,old in paths.items():
  actual=add(path)
  if actual!=old:mismatches.append({'path':path,'094':old,'current':actual})
 rows.append({'candidate':r['candidate'],'mode':r['mode'],'binary':r['binary'],'binary_sha256':add(r['binary']),'actual_build_command_receipt':cmd,'receipt':str(report),'receipt_sha256':add(report),'translation_unit':r['translation_unit'],'active_dependency_paths':list(r['dependencies']),'link_objects':r['link_object_hashes'],'include_graph_receipt':str(P/'agents/094/dependencies.json')})
m=json.loads((P/'agents/076/manifest.json').read_text())
assert sha(P/'agents/076/manifest.json')=='461d6d3659ed8eee9d4c86270898df0f0b6f15225a3b70264fe81749a4db2635'
assert sha(P/'agents/076/plan.json')=='9331109e8ef4bc438b00f03bc1f918c94dba2a985727c56cbcd623cab36cc286'
for c in m['cases']:assert add(c['path'])==c['file_sha256']
for f in ['agents/076/manifest.json','agents/076/plan.json','agents/076/freeze.py','agents/094/dependencies.json','agents/094/commands.json','agents/094/cmsis.json','resources.json','coordinator/final-measurement-plan.json','agents/097/freeze.py']:add(P/f)
for p in ['/private/tmp/fatstack-stable-island-final/host','/private/tmp/fatstack-1.3.0/Fatstack/build/native/fatstack.dylib',sys.executable,'/private/tmp/fatstack-r3-host-errors/dsp-lab/src/dsp_lab/hosts.py',str(P.parents[1]/'adaptive-oversampling/run_study.py')]:
 if pathlib.Path(p).exists():add(p)
clang=subprocess.run(['xcrun','--find','clang++'],capture_output=True,text=True,check=True).stdout.strip();add(clang)
import dsp_lab, numpy
for mod in [dsp_lab,numpy]:
 if mod.__file__:add(mod.__file__)
lock={'worker_id':'097','created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'status':'LOCKED_AWAITING_EXPLICIT_GO_NO_OUTPUTS','candidate_names':names,'candidate_count':8,'library_count':len(rows),'input_count':len(m['cases']),'candidate_outputs_generated':0,'candidates':rows,'file_sha256':files,'094_current_mismatches':mismatches,'host':{'platform':platform.platform(),'machine':platform.machine(),'python':sys.version,'compiler':subprocess.run([clang,'--version'],capture_output=True,text=True).stdout},'limitations':['Current source/dependency/flags/binary identities only;094 historical SDK/compiler source-to-binary closure gaps remain.','No full-chain qualified reference exists for076; quality-over1x fidelity acceptance remains inconclusive unless independently qualified per frozen plan.','No candidate rendering occurred before this lock.']}
assert len(rows)==24 and not mismatches,mismatches
(H/'LOCK.json').write_text(json.dumps(lock,indent=2)+'\n');print(json.dumps({'path':str(H/'LOCK.json'),'sha256':sha(H/'LOCK.json'),'candidates':8,'libraries':len(rows),'inputs':len(m['cases']),'hashed_files':len(files),'mismatches':len(mismatches)}))
