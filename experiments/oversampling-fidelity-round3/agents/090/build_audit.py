from pathlib import Path
import json
from dsp_lab.provenance import sha256,write_json
A=Path(__file__).resolve().parent;campaign=A.parents[1];resources=json.loads((campaign/'resources.json').read_text());rows=[]
for name in ['guardband','permit045','balanced','sparse050','contiguous','balanced_contiguous']:
 r=resources['round3_candidates'][name];p=campaign/r['report'];d=json.loads(p.read_text());cmds={}
 for kind in ['fixed','adaptive']:
  hits=[c for c in d['commands'] if isinstance(c,list) and '-o' in c and c[c.index('-o')+1]==r[kind]]
  assert len(hits)==1,(name,kind,len(hits));cmds[kind]=hits[0]
 def norm(c):
  z=list(c);i=z.index('-o');del z[i:i+2];return [s for s in z if s!='-DFATSTACK_ISLAND_AUTO=1']
 assert norm(cmds['fixed'])==norm(cmds['adaptive']),name
 source=next(Path(s) for s in cmds['fixed'] if s.endswith('/src/Fatstack.cpp'))
 assert '-ffp-contract=off' in cmds['fixed'] and '-fno-fast-math' in cmds['fixed']
 rows.append(dict(candidate=name,report_path=str(p),report_sha256=sha256(p),same_command_except_output_and_auto_macro=True,commands=cmds,source_sha256=sha256(source),limiter_header_sha256=sha256(source.parent/'LimiterIsland.h')))
write_json(A/'build-audit.json',dict(rows=rows,limitations=['Recorded build-command identity and current source hashes do not reconstruct immutable historical compiler/system headers. Worker094 owns full closure.']))
p=A/'result.json';d=json.loads(p.read_text());d['build_audit']='build-audit.json';d['hashes'][str(A/'build-audit.json')]=sha256(A/'build-audit.json');d['hashes'][str(Path(__file__))]=sha256(Path(__file__));write_json(p,d)
