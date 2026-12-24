import json, pathlib, subprocess, hashlib, os, shutil
R=pathlib.Path(__file__).resolve().parents[2]; A=pathlib.Path(__file__).resolve().parent; O=pathlib.Path('/private/tmp/fatstack-r3-086'); O.mkdir(exist_ok=True)
sdk=pathlib.Path('/Users/cnolet/Documents/New project 2/FATSTACK-build/mpc-plugin-builder-sdk'); zig=sdk/'.sdk-tools/zigenv/bin/python-zig'
# Use the direct installed executable, avoiding Python package setup or downloads.
zig=pathlib.Path('/private/tmp/voxshift-formant-env/lib/python3.13/site-packages/ziglang/zig')
records=[]; hashes={}
def digest(p):
 p=pathlib.Path(p)
 if p.is_file(): hashes[str(p)]=hashlib.sha256(p.read_bytes()).hexdigest()
def run(cmd,label,timeout=40,env=None):
 try:
  p=subprocess.run(list(map(str,cmd)),capture_output=True,text=True,timeout=timeout,env=env); code=p.returncode; stdout=p.stdout; stderr=p.stderr
 except subprocess.TimeoutExpired as e: code='timeout'; stdout=(e.stdout or b'').decode() if isinstance(e.stdout,bytes) else e.stdout or ''; stderr=(e.stderr or b'').decode() if isinstance(e.stderr,bytes) else e.stderr or ''
 rec={'label':label,'command':list(map(str,cmd)),'returncode':code,'stdout':stdout,'stderr':stderr}; records.append(rec); (O/(label+'.log')).write_text(stdout+'\n'+stderr); print(label,code,flush=True); return code
for name,report in [('balanced','balanced.json'),('balanced_contiguous','balanced-contiguous.json')]:
 data=json.loads((R/'coordinator/results'/report).read_text())
 for mode,cmd in zip(['default','fixed','adaptive'],data['commands'][:3]):
  cmd=list(cmd); out=O/(name+'-'+mode+'.dylib'); cmd[cmd.index('-o')+1]=str(out)
  run(cmd,name+'-'+mode+'-native')
  digest(out)
  for arg in cmd:
   if pathlib.Path(arg).is_file(): digest(arg)
  stage=pathlib.Path('/private/tmp/fatstack-r3-'+name.replace('_','-'))
  for root in [stage/'src',stage/'dsp-lab/src/dsp_lab/include']:
   for p in sorted(root.rglob('*')):
    if p.is_file(): digest(p)
  if mode=='adaptive':
   # Full wrapper translation-unit cross-compilation first. No native objects can satisfy an ELF link.
   base=[x for x in cmd if not x.endswith('.o') and x not in ['clang++','-dynamiclib','-shared']]
   i=base.index('-isystem'); del base[i:i+2]; i=base.index('-o'); del base[i:i+2]
   for target,cpu in [('arm-linux-gnueabihf.2.31','cortex_a17'),('aarch64-linux-gnu.2.31','cortex_a55')]:
    label=name+'-'+('arm32' if target.startswith('arm-') else 'arm64')
    env=os.environ.copy();env['ZIG_GLOBAL_CACHE_DIR']=str(O/'zig-global');env['ZIG_LOCAL_CACHE_DIR']=str(O/'zig-local')
    cc=[zig,'c++','-target',target,'-mcpu='+cpu,*base,'-fPIC','-c','-o',O/(label+'.o')]
    status=run(cc,label+'-compile',45,env)
    if status==0:
     digest(O/(label+'.o'));run(['file',O/(label+'.o')],label+'-file')
     # Retain a true link attempt; unresolved external CMSIS functions must not be hidden by allowing shared-library undefineds.
     link=[zig,'c++','-target',target,'-mcpu='+cpu,'-shared','-Wl,--no-undefined',O/(label+'.o'),'-o',O/(label+'.so')]
     run(link,label+'-link',45,env);digest(O/(label+'.so'))
for p in O.glob('*.dylib'):
 run(['file',p],p.stem+'-file');run(['otool','-L',p],p.stem+'-dependencies')
digest(zig);digest(sdk/'tools/build.py');digest(__file__)
result={'worker_id':'086','question':'Build actual ARM32/ARM64 current candidate variants with production contraction flags and inspect ISA dependencies.','kind':'bounded_compile_link_audit','status':'complete_with_limits','method':'Six frozen current native wrapper commands; actual full adaptive wrapper cross-target compile and strict unresolved-symbol link attempts. No network, timing, runtime or device operations.','commands':records,'sha256':hashes,'scalar_metrics':{'native_builds_passed':sum(x['returncode']==0 and x['label'].endswith('-native') for x in records),'cross_compiles_passed':sum(x['returncode']==0 and x['label'].endswith('-compile') for x in records),'cross_links_passed':sum(x['returncode']==0 and x['label'].endswith('-link') for x in records)},'failures':[x for x in records if x['returncode']!=0],'arithmetic_policy':'Frozen candidate commands explicitly use -ffp-contract=off -fno-fast-math. SDK production build.py uses -O2 and no explicit contraction setting; these receipts must not be called production-contraction parity.','conclusion':'See measured build outcomes; macOS ARM64 compilation is not MPC Linux execution.','limitations':['No audio processing, speed, hardware, installation, listening or numerical cross-platform parity tested.','Cross attempts cover adaptive wrappers, not all six full ELF links.','Strict cross links intentionally exclude incompatible Mach-O CMSIS objects; missing cross CMSIS symbols are a dependency blocker, not a candidate source failure.'],'runnable_artifact_path':str(O)}
(A/'result.json').write_text(json.dumps(result,indent=2)+'\n')
