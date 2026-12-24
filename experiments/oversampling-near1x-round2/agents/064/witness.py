from pathlib import Path
import sys,json,hashlib
import numpy as np
from types import SimpleNamespace
from dsp_lab import signals
from dsp_lab.provenance import sha256,write_json
from dsp_lab.hosts import render_float32
ROOT=Path(__file__).resolve().parents[4];HERE=Path(__file__).resolve().parent;OUT=Path('/private/tmp/fatstack-r2-064');sys.path.insert(0,str(ROOT/'experiments/adaptive-oversampling'));import run_study as study
rows=[];raw={}
for block in [37,511]:
 event=((16384+block-1)//block)*block;n=65536;t=signals.time_axis(48000,n);v=signals.tone(t-(event-32)/48000+1/(4*22500),22500,.4);x=signals.stereo(v,-.31*v).astype('f4');x[:2048]=0;x[-4096:]=0
 for name,lib in [('cmsis_lut',Path('/private/tmp/fatstack-r2-composed/cmsis-lut-plateau/auto.dylib')),('simd043',Path('/private/tmp/fatstack-r2-043/auto.dylib'))]:
  outputs={}
  for policy in ['8x','switch_8_to_4']:
   a=SimpleNamespace(output=OUT,plugin=lib);trace=OUT/('witness-'+name+'-'+str(block)+'-'+policy+'.json');cmd=study.command(a,'render',48000,block,[0,0,0],policy,False,n)+[str(trace)];outputs[policy]=render_float32(cmd,x);raw[name+'_'+str(block)+'_'+policy]=outputs[policy]
  fixed=outputs['8x'];sw=outputs['switch_8_to_4'];d=sw.astype(float)-fixed.astype(float);jump=sw[event].astype(float)-sw[event-1].astype(float);refjump=fixed[event].astype(float)-fixed[event-1].astype(float)
  rows.append(dict(library=name,block=block,event_frame=event,old_ceiling=8,new_ceiling=4,input_sha256=hashlib.sha256(x.tobytes()).hexdigest(),full_vs_static8=study.score(fixed,sw,48000),pre_event_unequal_words=int(np.count_nonzero(sw[:event].view('u4')!=fixed[:event].view('u4'))),event_jump_per_channel=jump.tolist(),counterfactual_static8_jump_per_channel=refjump.tolist(),event_jump_change_per_channel=(jump-refjump).tolist(),largest_change_from_static8_in_512frames=float(np.max(np.abs(d[event:event+512]))),interpretation='Actual abrupt event response versus continuing8x; afterevent targetchanges to4x, therefore wholewaveform mismatch is not a preservationfailure torequiredsamecontrols. NaturalHFadjacentjumps are not clicks. This measuresboundarychange only, notperceptualacceptance.'))
np.savez(OUT/'cap-decrease-witness.npz',**raw);write_json(HERE/'cap-decrease-witness.json',{'question':'Existing immediate8to4cap-decrease boundary response, 22500Hz numeric diagnostic','cases':rows,'raw_sha256':sha256(OUT/'cap-decrease-witness.npz'),'recipe_sha256':sha256(Path(__file__))});print(json.dumps([{k:r[k] for k in ['library','block','event_frame','pre_event_unequal_words','event_jump_change_per_channel','largest_change_from_static8_in_512frames']} for r in rows]))
p=HERE/'result.json';x=json.loads(p.read_text());x['cap_decrease_witness']='cap-decrease-witness.json';x['hashes'][str(HERE/'cap-decrease-witness.json')]=sha256(HERE/'cap-decrease-witness.json');x['hashes'][str(Path(__file__))]=sha256(Path(__file__));x['scalar_results']['cap_decrease_witnesses']=len(rows);write_json(p,x)
