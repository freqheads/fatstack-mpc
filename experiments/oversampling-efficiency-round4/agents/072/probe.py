import pathlib,json,hashlib,subprocess,struct,datetime
A=pathlib.Path(__file__).resolve().parent
T=pathlib.Path('/private/tmp/fatstack-r4-072')
P=pathlib.Path('experiments/oversampling-fidelity-round3/agents/086/result.json')
old=json.loads(P.read_text()); tool='/Library/Developer/CommandLineTools/usr/bin/llvm-objdump'
r={'worker_id':'072','question':'ARM32 ARM64 link versus runtime scope audit','utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'status':'complete_static_audit','commands':[],'artifacts':[],'negative_controls':[],'historical_recipe_evidence':[]}
for p in sorted(pathlib.Path('/private/tmp/fatstack-r3-086').glob('*sdk-default.so')):
 b=p.read_bytes(); x={'path':str(p),'size':len(b),'sha256':hashlib.sha256(b).hexdigest(),'elf_magic':b[:4].hex(),'elf_class':b[4],'endianness':b[5],'e_type':struct.unpack_from('<H',b,16)[0],'e_machine':struct.unpack_from('<H',b,18)[0]}
 x['e_flags']=hex(struct.unpack_from('<I',b,36 if b[4]==1 else 48)[0]); x['prior_recorded_sha256']=old['sha256'].get(str(p)); x['matches_prior_recorded_hash']=x['sha256']==x['prior_recorded_sha256']
 for opts in [['file'],[tool,'--private-headers'],[tool,'--dynamic-syms']]:
  cmd=opts+[str(p)];c=subprocess.run(cmd,capture_output=True,text=True,timeout=20);entry={'command':cmd,'returncode':c.returncode}
  if opts==['file']: x['file']=c.stdout.strip();entry['stdout']=c.stdout;entry['stderr']=c.stderr
  else:
   log=T/(p.stem+('-headers.txt' if '--private-headers' in opts else '-symbols.txt'));log.write_text(c.stdout+c.stderr);entry.update(log=str(log),sha256=hashlib.sha256(log.read_bytes()).hexdigest());
   if '--private-headers' in opts: x['needed']=[s.strip() for s in c.stdout.splitlines() if 'NEEDED' in s];x['flags']=[s.strip() for s in c.stdout.splitlines() if 'flags' in s.lower()]
   else:
    lines=c.stdout.splitlines();x['undefined_dynamic_symbol_count']=sum('*UND*' in s for s in lines);x['undefined_cmsis_fir_symbols']=[s for s in lines if '*UND*' in s and 'arm_fir' in s];x['defined_cmsis_fir_symbols']=[s.strip() for s in lines if '*UND*' not in s and 'arm_fir' in s]
  r['commands'].append(entry)
 r['artifacts'].append(x)
 for c in old['commands']:
  if p.stem in c.get('label','') and ('compile' in c['label'] or 'link' in c['label']): r['historical_recipe_evidence'].append(c)
# Negative architecture control: the genuine ARM32 artifact must fail an ARM64 gate.
a=next(x for x in r['artifacts'] if x['elf_class']==1)
r['negative_controls'].append({'name':'ARM32 presented as ARM64','path':a['path'],'required_class':2,'required_machine':183,'actual_class':a['elf_class'],'actual_machine':a['e_machine'],'accepted':a['elf_class']==2 and a['e_machine']==183,'expected_rejection':True})
# Negative header control: copy only; break ELF magic without touching original.
p=pathlib.Path(a['path']);b=bytearray(p.read_bytes());b[:4]=b'NOPE';bad=T/'corrupted-header.so';bad.write_bytes(b)
for cmd in [['file',str(bad)],[tool,'--private-headers',str(bad)]]:
 c=subprocess.run(cmd,capture_output=True,text=True,timeout=20);r['commands'].append({'command':cmd,'returncode':c.returncode,'stdout':c.stdout,'stderr':c.stderr})
r['negative_controls'].append({'name':'broken ELF magic','path':str(bad),'sha256':hashlib.sha256(b).hexdigest(),'magic_is_elf':b[:4]==b'\x7fELF','expected_rejection':True})
r['source_hashes']={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in [P,A/'probe.py',pathlib.Path('experiments/oversampling-fidelity-round3/README.md')]}
r['scalar_metrics']={'surviving_target_libraries':len(r['artifacts']),'arm32_count':sum(x['e_machine']==40 and x['elf_class']==1 for x in r['artifacts']),'arm64_count':sum(x['e_machine']==183 and x['elf_class']==2 for x in r['artifacts']),'undefined_cmsis_fir_count':sum(len(x['undefined_cmsis_fir_symbols']) for x in r['artifacts']),'negative_controls':2,'actual_mpc_executions_this_audit':0}
r['policy']='Historical successful SDK-default compile recipes have -O2 and no explicit -ffp-contract or fast-math override; prior native recipes explicitly use -ffp-contract=off -fno-fast-math. ELF headers alone do not encode/prove full FP policy. Historical commands retained, not re-executed.'
r['failures']=['readelf and llvm-readelf unavailable on PATH; used Apple llvm-objdump private headers and dynamic symbols plus raw ELF header checks.','Whole /private/tmp discovery hit an unrelated unreadable codex-daemon directory; audit subsequently bounded to known surviving r3-086 paths.','One broad tool-discovery command hit its 10-second timeout; no build or capture was started.']
r['limitations']=['No new target link/build or execution; historical successful strict --no-undefined commands are provenance only.','Four adaptive artifacts only, not target default/fixed variants and not round4 modified candidates.','Dynamic imported libc/libm/pthread/dl symbols may remain: no unresolved FIR symbols does not prove on-device loader closure, ABI availability, runtime safety or arithmetic equality.','No actual MPC execution evidence in the inspected prior README or worker086 records; this is a bounded evidence scope, not proof that no external evidence exists.','No audio, CPU timings, listening, installation, device or network operations. No production or shared files changed.']
r['conclusion']='Existing ELF targets and historical links establish offline ARM build scope only; actual MPC loading, signal behavior, same-policy parity and CPU remain unqualified.'
(A/'result.json').write_text(json.dumps(r,indent=2)+'\n')
print(json.dumps(r['scalar_metrics'],indent=2))
