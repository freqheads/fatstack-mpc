from pathlib import Path
import json
from dsp_lab.provenance import sha256,write_json
B=Path('experiments/oversampling-efficiency-round4');O=B/'agents/096';r=json.loads((O/'result.json').read_text());y=json.loads((B/'coordinator/results/noise-holds.json').read_text())
r['commands'].append('/private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-efficiency-round4/agents/096/close_records.py')
r['source_build_commands']=[c for c in y['commands'] if '-dynamiclib' in c['argv']]
r['source_gate_recount']={}
for hold in ['long','support']:
 for variant in ['adaptive','fixed']:
  cases=[a for a in y['cases'] if a['hold']==hold and a['variant']==variant]
  r['source_gate_recount'][hold+'-'+variant]={'records':len(cases),'word_exact':sum(a['metrics']['unequal_float_words']==0 for a in cases),'engineering_screen_pass':sum(a['metrics']['screen_pass'] for a in cases),'complete_original_frames':all(a['metrics']['original_frames']==a['metrics']['compared_frames'] and a['metrics']['candidate_offset_frames']==0 and a['metrics']['normalization']=='none' for a in cases)}
r['audit_source_sha256']={str(q):sha256(q) for q in [O/'audit.py',O/'close_records.py']};write_json(O/'result.json',r)
