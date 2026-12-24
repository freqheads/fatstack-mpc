"""Read-only package header byte comparison, supplementing audit.py."""
from pathlib import Path
import sys,json,zipfile,tarfile,hashlib
sys.path.insert(0,'/Users/cnolet/Documents/New project 2/fatstack-cmsis-study/dsp-lab/src')
from dsp_lab.provenance import sha256,write_json
out=Path(__file__).parent;root=Path('/private/tmp/fatstack-r4-noise-package');tree=root/'dsp-lab/src/dsp_lab/include/dsp_lab';wheel=next((root/'dist').glob('*.whl'));sdist=next((root/'dist').glob('*.tar.gz'));inc=root/'wheel-venv/lib/python3.13/site-packages/dsp_lab/include/dsp_lab';closure=[]
with zipfile.ZipFile(wheel) as z,tarfile.open(sdist) as t:
 for p in sorted(tree.glob('*.hpp')):
  w='dsp_lab/include/dsp_lab/'+p.name;s=next(n for n in t.getnames() if n.endswith('/src/'+w));h=sha256(p)
  closure.append({'name':p.name,'source':h,'wheel':hashlib.sha256(z.read(w)).hexdigest(),'sdist':hashlib.sha256(t.extractfile(s).read()).hexdigest(),'installed':sha256(inc/p.name)})
write_json(out/'package-header-closure.json',closure)
r=json.load(open(out/'result.json'));r['package_header_closure']={'headers':len(closure),'all_four_byte_identical':all(len(set(v for k,v in x.items() if k!='name'))==1 for x in closure)};r['original_build_identity_fields']=json.load(open(out/'historical-build-fields.json'));r['plan_sha256']=sha256(out/'PLAN.json');r['audit_sha256']=sha256(out/'audit.py');r['header_closure_script_sha256']=sha256(Path(__file__));r['report_hashes']={p.name:sha256(p)for p in [out/'checks.json',out/'observed-byte-census.json',out/'package-header-closure.json']};write_json(out/'result.json',r)
print(r['package_header_closure'])
