import pathlib,subprocess,json,re,hashlib
A=pathlib.Path(__file__).resolve().parent;O=pathlib.Path('/private/tmp/fatstack-r3-086');d=json.loads((A/'result.json').read_text());tool='/Library/Developer/CommandLineTools/usr/bin/llvm-objdump';audits=[]
for p in sorted(O.glob('*sdk-default.so')):
 rec={'binary':str(p)}
 for mode in ['--private-headers','--disassemble']:
  cmd=[tool,mode,str(p)];x=subprocess.run(cmd,capture_output=True,text=True);log=O/(p.stem+mode+'.txt');log.write_text(x.stdout+x.stderr);d['commands'].append({'label':p.stem+mode,'command':cmd,'returncode':x.returncode,'stdout_path':str(log),'stderr':x.stderr});d['sha256'][str(log)]=hashlib.sha256(log.read_bytes()).hexdigest()
  if mode=='--private-headers':rec['needed']=[line.strip() for line in x.stdout.splitlines() if 'NEEDED' in line];rec['elf_flags']=[line.strip() for line in x.stdout.splitlines() if 'flags' in line.lower()]
  else:
   rec['neon_float_vector_instruction_lines']=sum(bool(re.search(r'\b(vmla\.f32|vadd\.f32|vmul\.f32|fmla\s+v|fadd\s+v|fmul\s+v)',line)) for line in x.stdout.splitlines());rec['fused_instruction_lines']=sum(bool(re.search(r'\b(vfma|vfnma|fmla|fmadd|fmsub|fnmadd|fnmsub)\b',line)) for line in x.stdout.splitlines());rec['note']='Static mnemonic counts are compiler output evidence, not dynamic coverage or parity.'
 audits.append(rec)
d['isa_dependency_audit']=audits;d['input_hashes']='Not applicable: compilation-only; no signal inputs.';d['status']='complete_compile_link_only';d['sha256'][str(pathlib.Path(__file__))]=hashlib.sha256(pathlib.Path(__file__).read_bytes()).hexdigest();(A/'result.json').write_text(json.dumps(d,indent=2)+'\n');print(json.dumps({'metrics':d['scalar_metrics'],'audit':audits},indent=2))
