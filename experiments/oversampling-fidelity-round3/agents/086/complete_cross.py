import json,pathlib,subprocess,os,hashlib
A=pathlib.Path(__file__).resolve().parent; O=pathlib.Path('/private/tmp/fatstack-r3-086'); d=json.loads((A/'result.json').read_text()); zig='/Users/cnolet/Documents/New project 2/FATSTACK-build/mpc-plugin-builder-sdk/.sdk-tools/zigenv/lib/python3.13/site-packages/ziglang/zig'; cmsis=pathlib.Path('/private/tmp/fatstack-r2-cmsis'); env=os.environ.copy();env.update(ZIG_GLOBAL_CACHE_DIR=str(O/'zig-global'),ZIG_LOCAL_CACHE_DIR=str(O/'zig-local'))
def h(p):d['sha256'][str(p)]=hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def run(cmd,label):
 try:
  p=subprocess.run(list(map(str,cmd)),capture_output=True,text=True,timeout=30,env=env);rc=p.returncode;out=p.stdout;err=p.stderr
 except subprocess.TimeoutExpired:rc='timeout';out='';err='Bounded 30 second timeout'
 r=dict(label=label,command=list(map(str,cmd)),returncode=rc,stdout=out,stderr=err);d['commands'].append(r);(O/(label+'.log')).write_text(out+'\n'+err);print(label,rc,flush=True);return rc
for arch,target,cpu in [('arm32','arm-linux-gnueabihf.2.31','cortex_a17'),('arm64','aarch64-linux-gnu.2.31','cortex_a55')]:
 objects=[]
 for kind in ['f32','f64']:
  for stem in ['arm_fir_','arm_fir_init_','arm_fir_decimate_','arm_fir_decimate_init_']:
   src=cmsis/'Source/FilteringFunctions'/(stem+kind+'.c');obj=O/(arch+'-'+stem+kind+'.o');cmd=[zig,'cc','-target',target,'-mcpu='+cpu,'-O2','-fPIC','-D__GNUC_PYTHON__','-DDISABLEFLOAT16','-DARM_MATH_NEON','-DARM_MATH_LOOPUNROLL',*[ '-I'+str(cmsis/x) for x in ['Include','PrivateInclude','ComputeLibrary/Include']],'-c',src,'-o',obj]
   if run(cmd,arch+'-'+stem+kind)==0:objects.append(obj);h(src);h(obj)
 for name in ['balanced','balanced_contiguous']:
  prior=next(x for x in d['commands'] if x['label']==name+'-'+arch+'-compile')['command'];cmd=[zig]+[x for x in prior[1:] if x not in ['-ffp-contract=off','-fno-fast-math']];obj=O/(name+'-'+arch+'-sdk-default.o');cmd[cmd.index('-o')+1]=str(obj)
  if run(cmd,name+'-'+arch+'-sdk-default-compile')==0:
   h(obj);out=O/(name+'-'+arch+'-sdk-default.so');link=[zig,'c++','-target',target,'-mcpu='+cpu,'-shared','-Wl,--no-undefined',obj,*objects,'-o',out]
   if run(link,name+'-'+arch+'-sdk-default-link')==0:h(out);run(['file',out],name+'-'+arch+'-sdk-default-file')
# Record macro-level target ISA policies without claiming dynamic instruction coverage.
for arch,target,cpu in [('arm32','arm-linux-gnueabihf.2.31','cortex_a17'),('arm64','aarch64-linux-gnu.2.31','cortex_a55')]:run([zig,'cc','-target',target,'-mcpu='+cpu,'-dM','-E','-x','c','/dev/null'],arch+'-isa-macros')
h(zig);h(__file__)
d['scalar_metrics'].update(production_default_cross_compiles_passed=sum(x['returncode']==0 and x['label'].endswith('sdk-default-compile') for x in d['commands']),production_default_cross_links_passed=sum(x['returncode']==0 and x['label'].endswith('sdk-default-link') for x in d['commands']))
d['failures']=[x for x in d['commands'] if x['returncode']!=0];d['arithmetic_policy']+=' Follow-up builds remove both explicit overrides to use SDK default contraction; cross CMSIS objects also use compiler defaults. Neither arithmetic equivalence nor execution has been checked.'
d['limitations']=['No audio processing, speed, hardware, installation, listening or numerical cross-platform parity tested.','Six native receipts use frozen contraction-off study flags. Four adaptive full ELF receipts use SDK default contraction; default/fixed variants are not cross linked.','Initial deliberate no-dependency strict-link failures remain recorded even if follow-up full links pass.','ISA feature macros and ELF file headers are compile requirements, not runtime instruction coverage.']
d['conclusion']='Six native frozen builds pass. Follow-up actual ARM32/ARM64 adaptive compile/link outcomes and complete dependency attempts are retained separately under SDK default contraction; no MPC execution claim.'
(A/'result.json').write_text(json.dumps(d,indent=2)+'\n')
