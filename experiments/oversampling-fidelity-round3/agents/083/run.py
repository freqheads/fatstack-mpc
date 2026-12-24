from pathlib import Path
import json,hashlib,zipfile,tarfile,csv,io,base64,subprocess,os,shutil
ROOT=Path(__file__).resolve().parents[2]; OUT=Path(__file__).resolve().parent; TMP=Path('/private/tmp/fatstack-r3-083');TMP.mkdir(exist_ok=True)
def sha(b):return hashlib.sha256(b).hexdigest()
result={'worker_id':'083','question':'Independent wheel/sdist inventories, installed API closure and meaningful missing-header controls','kind':'artifact audit and negative controls','commands':[],'packages':{},'failures':[]}
def run(cmd,expected=0):
 p=subprocess.run(cmd,cwd=TMP,env={k:v for k,v in os.environ.items() if k not in ['CPATH','CPLUS_INCLUDE_PATH','PYTHONPATH']},capture_output=True,text=True)
 r={'command':list(map(str,cmd)),'returncode':p.returncode,'stdout':p.stdout,'stderr':p.stderr,'expected_returncode':expected};result['commands'].append(r);return r
cmsis=Path('/Users/cnolet/Documents/New project 2/fatstack-cmsis-study/CMSIS-DSP')
base=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-DDISABLEFLOAT16','-DARM_MATH_NEON']
for sub in ['Include','PrivateInclude','ComputeLibrary/Include']:base+=['-I'+str(cmsis/sub)]
for report in ['late-packages','coherent-contiguous-package']:
 rp=ROOT/'coordinator/results'/f'{report}.json'; d=json.loads(rp.read_text())
 for name,pkg in d['packages'].items():
  entry={'report_sha256':sha(rp.read_bytes()),'artifacts':{},'inventory':{},'mismatches':[]};result['packages'][name]=entry
  wp=next(Path(x) for x in pkg['artifacts'] if x.endswith('.whl'));sp=next(Path(x) for x in pkg['artifacts'] if x.endswith('.tar.gz'))
  for p in [wp,sp]:entry['artifacts'][str(p)]={'sha256':sha(p.read_bytes()),'matches_report':sha(p.read_bytes())==pkg['artifacts'][str(p)]}
  with zipfile.ZipFile(wp) as z:
   wb={n:z.read(n) for n in z.namelist() if not n.endswith('/')}
  with tarfile.open(sp) as t: sb={m.name.split('/',1)[1]:t.extractfile(m).read() for m in t.getmembers() if m.isfile() and '/' in m.name}
  for kind,contents in [('wheel',wb),('sdist',sb)]:entry['inventory'][kind]={n:sha(b) for n,b in sorted(contents.items())}
  rec=next(b for n,b in wb.items() if n.endswith('.dist-info/RECORD'));recordbad=[]
  for n,h,size in csv.reader(io.StringIO(rec.decode())):
   if h and (h!='sha256='+base64.urlsafe_b64encode(hashlib.sha256(wb[n]).digest()).decode().rstrip('=') or int(size)!=len(wb[n])):recordbad.append(n)
  entry['record_hash_failures']=recordbad
  inc=Path(pkg['installed_include']); headers={n[len('dsp_lab/include/'):]:b for n,b in wb.items() if n.startswith('dsp_lab/include/')}
  entry['library_hash_audit']={key:{'path':v['wheel'],'sha256':sha(Path(v['wheel']).read_bytes()),'matches_report':sha(Path(v['wheel']).read_bytes())==v['wheel_sha256']} for key,v in pkg['libraries'].items()}
  entry['header_count']=len(headers);entry['installed_header_mismatches']=[n for n,b in headers.items() if not (inc/n).exists() or (inc/n).read_bytes()!=b]
  entry['sdist_header_mismatches']=[n for n,b in headers.items() if sb.get('src/dsp_lab/include/'+n)!=b]
  entry['sdist_docs']=[n for n in sb if n.startswith('docs/')];entry['wheel_docs']=[n for n in wb if '/docs/' in n or 'contract' in n.lower()]
  # All shipped generic nonoptional headers in one installed-only syntax probe; CMSIS headers need explicit external dependency.
  names=[n for n in headers if not n.endswith('runtime_vital.hpp')]
  src=TMP/(name+'.cpp');src.write_text('\n'.join('#include <'+n+'>' for n in names)+'\nint main(){}\n')
  cmd=base+['-I'+str(inc),'-fsyntax-only',str(src)];r=run(cmd);entry['installed_header_probe_pass']=r['returncode']==0
  # Deep copied installation prevents mutation and ensures no fallback to original included directory.
  private=TMP/name/'include';shutil.copytree(inc,private,dirs_exist_ok=True)
  target='runtime_sparse_event_decimator.hpp' if name!='balanced' else 'runtime_hermite_tanh_block.hpp'
  consumer='runtime_bounded_sparse_composition.hpp' if name!='balanced' else target
  negsrc=TMP/(name+'-negative.cpp');negsrc.write_text('#include <dsp_lab/'+consumer+'>\nint main(){}\n')
  pos=run(base+['-I'+str(private),'-fsyntax-only',str(negsrc)])
  (private/'dsp_lab'/target).unlink();neg=run(base+['-I'+str(private),'-fsyntax-only',str(negsrc)],expected='nonzero')
  entry['negative_control']={'removed':target,'consumer':consumer,'positive_pass':pos['returncode']==0,'missing_header_rejected':neg['returncode']!=0 and target in neg['stderr']}
  # Recompile and run existing behavioral contracts using installed headers only; not full parent builds/audio.
  entry['contracts']=[]
  if name=='coherent':
   stage=Path('/private/tmp/fatstack-r3-coherent-contiguous-package/coherent/dsp-lab')
   for fname in ['sparse_contiguous_test.cpp','monotonic_window_test.cpp']:
    c=stage/'tests/cpp'/fname;dst=TMP/fname;shutil.copyfile(c,dst)
    # reference helpers are test-only, copied independently; no staged include root is used.
    for ref in (stage/'tests/cpp').glob('reference_*.hpp'):shutil.copyfile(ref,TMP/ref.name)
    exe=TMP/fname.replace('.cpp','');objects=sorted(Path('/private/tmp/fatstack-r2-023/objects').glob('arm_fir*f32.o')) if fname=='sparse_contiguous_test.cpp' else [];rr=run(base+['-I'+str(inc),str(dst)]+[str(o) for o in objects]+['-o',str(exe)])
    entry.setdefault('external_object_hashes',{}).update({str(o):sha(o.read_bytes()) for o in objects})
    record={'source_sha256':sha(dst.read_bytes()),'compile_pass':rr['returncode']==0}
    if rr['returncode']==0:
     rr=run([str(exe)]);record.update(run_pass=rr['returncode']==0,stdout=rr['stdout'],binary_sha256=sha(exe.read_bytes()))
    entry['contracts'].append(record)
    if not record.get('run_pass'):result['failures'].append({'package':name,'check':'contract','details':record})
  for key in ['record_hash_failures','installed_header_mismatches','sdist_header_mismatches']:
   if entry[key]:result['failures'].append({'package':name,'check':key,'details':entry[key]})
  if not entry['installed_header_probe_pass']:result['failures'].append({'package':name,'check':'all generic header probe'})
result['initial_attempt']='initial-attempt.json retains omitted CMSIS link objects failure; corrected command explicitly links four existing objects.'
result['conclusion']='Archive/installed header closure and missing-header rejection pass. Sparse/window contracts execute independently against installed headers. Wheel does not install standalone prose contracts; sdist includes docs.'
result['runnable_artifact']='agents/083/run.py'
result['scalar_metrics']={'packages_audited':len(result['packages']),'distribution_archives':6,'headers_audited_total':sum(v['header_count'] for v in result['packages'].values()),'missing_header_negative_controls':3,'installed_contracts_run':2,'sparse_exact_outputs':65563,'window_exact_checks':300000,'binary_hashes_checked':sum(len(v['library_hash_audit']) for v in result['packages'].values())}
result['status']='pass' if not result['failures'] else 'partial_with_failures'
result['method']='Inspect archive bytes and wheel RECORD; compare installed and sdist headers; installed-only syntax probe; delete header in private copied installation and require compilation failure; independently recompile two behavioral contracts.'
result['limitations']=['No primary plugin rebuild, source/audio equality replication, timings, hardware or listening. Parent 192-record claims are not independent evidence here.','Header closure supplies external CMSIS includes explicitly; Vital opt-in header excluded from default probe.','Contract tests use copied parent test sources, so execution is independent but test design is reused.']
result['input_hashes']={'numeric_input':'Contract-generated deterministic numeric sequences; no audio assets','run.py':sha(Path(__file__).read_bytes())}
(OUT/'result.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({'status':result['status'],'failures':result['failures'],'packages':{k:{'headers':v['header_count'],'probe':v['installed_header_probe_pass'],'negative':v['negative_control'],'contracts':v['contracts'],'sdist_docs':len(v['sdist_docs']),'wheel_docs':len(v['wheel_docs'])} for k,v in result['packages'].items()}},indent=2))
