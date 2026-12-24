"""Round-four independent tuple/control/metric audit; retained scalars only."""
from pathlib import Path
from itertools import product
import json,datetime,struct,ast,math
from dsp_lab.provenance import sha256
study=Path(__file__).resolve().parents[2];coord=study/'coordinator'
p=coord/'results/fresh-holdout.json';data=json.loads(p.read_text());plan=json.loads((coord/'final-evaluation-plan.json').read_text());lock=json.loads((coord/'final-source-lock.json').read_text());errors=[]
def require(ok,description):
 if not ok:errors.append(description)
def f32(x):return struct.unpack('<f',struct.pack('<f',x))[0]
def key(r):return tuple(r[k] for k in ['label','policy','profile','rate','block','ceiling'])
expected=set()
for profile,rate,block in product(plan['profiles'],plan['rates'],plan['callbacks']):
 expected.add(('released1x','actual-release-policy',profile,rate,block,1))
 for policy,factor,label in product(plan['policies'],plan['ceilings'],['corrected_fixed','long','support']):expected.add((label,policy,profile,rate,block,factor))
records={key(r):r for r in data['captures']};require(len(records)==len(data['captures'])==1200,'unique1200captures');require(set(records)==expected,'exact declared tuple closure')
require(data['source_lock_sha256']==sha256(coord/'final-source-lock.json'),'report source-lock binding');require(data['plan_sha256']==sha256(coord/'final-evaluation-plan.json'),'report plan binding');require(data['status']=='complete','complete status')
input_hashes={ast.literal_eval(k):v for k,v in lock['input_hashes'].items()}
for k,row in records.items():
 label,policy,profile,rate,block,factor=k;name=str(k)
 require(row['status']=='complete',name+' capture failure');require(row['input_sha256']==input_hashes[(profile,rate)],name+' input hash')
 binary=lock['release_anchor'] if label=='released1x' else lock['fresh_control'][policy] if label=='corrected_fixed' else lock['candidates'][label][policy]
 require(row['binary_sha256']==binary['sha256'],name+' binary hash');cmd=row['command'];require(cmd[0]==lock['hosts']['fresh']['path'] and cmd[1]==binary['path'],name+' host/library command')
 events=plan['events'] if profile==plan['event_case'] else[];require(cmd[2:7]==[str(rate),str(block),str(factor),str(int(bool(events))),'16397'],name+' settings command')
 trace=row['trace'];require(trace['sdk_stored_rate']==rate and trace['sdk_max_block']==block and trace['latency']==32 and trace['frames']==16397,name+' SDK/latency/frame readback')
 initial=[f32(2/3),f32(.65),f32(.60),.5,f32({1:0,2:1/3,4:2/3,8:1}[factor]),0,1]
 require(trace['normalized_initial']==initial,name+' seven-control readback')
 require([(e['sample'],e['Color']) for e in trace['events']]==[(t,f32(f32(v/100)*100))for t,v in events],name+' exact Color events')
 boundaries=sorted(set(range(0,16397,block))|{16397}|{t for t,v in events});sizes=[b-a for a,b in zip(boundaries,boundaries[1:])]
 require((trace['callbacks'],trace['minimum_callback'],trace['maximum_callback'])==(len(sizes),min(sizes),max(sizes)),name+' independent callback union')
 require(row['float_words']==32794 and row['finite_words']==32794 and row['nonfinite_words']==0,name+' complete finite stereo words')
 require(len(row['output_sha256'])==64,name+' output hash')
comparisons={tuple(r[k]for k in ['candidate','policy','profile','rate','block','ceiling']):r for r in data['comparisons']}
require(len(comparisons)==len(data['comparisons'])==768,'768 unique comparisons')
summary={}
for candidate in ['long','support']:
 rows=[r for r in data['comparisons'] if r['candidate']==candidate];stats=dict(cases=len(rows),screens=0,word_exact=0,release_cases=0,release_exact=0)
 for row in rows:
  metrics=row['matched_fixed'];screen=(metrics['residual_rms_dbfs']<=-70 and metrics['residual_peak_dbfs']<=-45 and metrics['worst_10ms_residual_rms_dbfs']<=-55 and (metrics['reference']['rms_dbfs']<=-80 or metrics['snr_db'] is not None and metrics['snr_db']>=60))
  require(screen==metrics['screen_pass'],'independent screen '+str(row)[:100]);require(metrics['original_frames']==metrics['compared_frames']==16397 and metrics['candidate_offset_frames']==0 and metrics['normalization']=='none','full record/no fitting')
  stats['screens']+=screen;exact=metrics['unequal_float_words']==0;stats['word_exact']+=exact
  common=tuple(row[k]for k in ['policy','profile','rate','block','ceiling']);require((records[(candidate,)+common]['output_sha256']==records[('corrected_fixed',)+common]['output_sha256'])==exact,'output hash versus exact-word scalar')
  if row['ceiling']==1:
   release=row['released1x_parity'];stats['release_cases']+=1;rexact=release['unequal_float_words']==0;stats['release_exact']+=rexact
   anchor=records[('released1x','actual-release-policy',row['profile'],row['rate'],row['block'],1)];require((records[(candidate,)+common]['output_sha256']==anchor['output_sha256'])==rexact,'release exact/hash parity')
 stats['worst_residual_rms_dbfs']=max(r['matched_fixed']['residual_rms_dbfs']for r in rows);stats['worst_residual_peak_dbfs']=max(r['matched_fixed']['residual_peak_dbfs']for r in rows)
 summary[candidate]=stats
result=dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),scope='Independent retained-record tuple/readback/primary-screen audit; no new audio or metric reconstruction from deleted arrays',capture_sha256=sha256(p),captures=len(records),comparisons=len(comparisons),summary=summary,errors=errors,pass_all=not errors,limits=['Complete output words are represented by frozen hashes/scalars; temporary arrays were released.','Passing the inherited engineering screen is not a listening threshold or full-chain fidelity proof.','Public SDK readback checks stored top-level rate/capacity, not every internal processing clock.'])
Path(__file__).with_name('fresh-review.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(dict(captures=len(records),comparisons=len(comparisons),summary=summary,errors=len(errors),first_errors=errors[:3])))
