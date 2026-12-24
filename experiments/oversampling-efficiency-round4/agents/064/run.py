"""Fatstack-specific regression reproduction; shared capture/metrics/workspaces stay DSP Lab."""
from pathlib import Path
import json,datetime,hashlib
import numpy as np
from dsp_lab.hosts import render_float32
from dsp_lab.workspace import audio_workspace
from dsp_lab.provenance import sha256,write_json
from dsp_lab.metrics import rms,db
H=Path(__file__).resolve().parent;R=H.parents[3];T=Path('/private/tmp/fatstack-r4-064')
M=json.loads((R/'experiments/oversampling-fidelity-round3/agents/076/manifest.json').read_text())
c=next(x for x in M['cases']if x['id']=='8000-color_controls');x=np.load(c['path']);assert sha256(c['path'])==c['file_sha256']
host=Path('/private/tmp/fatstack-r3-097/host');libs={p:{m:Path('/private/tmp/fatstack-r4-001')/p/(m+'.dylib')for m in ['fixed','adaptive']}for p in ['off','sdkdefault']}
plan=dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),question='Localize old 8k Color fixed/adaptive mismatch using unchanged verified host schedule',kind='fresh execution of old regression, not prospective holdout',input=c,rate=8000,blocks=[1,37,128,511],factors=[0,1,2,3],factor_meaning='index0/1/2/3=1x/2x/4x/8x',events=[False,True],prefix_frames=8248,prefix_reason='Exactly before fourth existing event; full and prefix callback schedules are identical before cut',event_samples=[1000,3448,5864,8248],controls_normalized=[24/36,.9,.7,42/72,'factor/3',0,1],physical_controls='Output 0dB, Fatness90, Color70 then0/100/19/83, Gain+6dB, AutoGainoff,Mix100%',scores='Complete stereo exactwords/raw RMS/peak, no fit/trim/normalization; time intervals diagnostic only',limits=['No new gate or fidelity/hearing inference','SDKdefault wrapper policy uses unchanged vendor objects','Prefix and eventsoff are diagnostics, all complete-record failures retained'])
write_json(H/'PLAN.json',plan)
locked=[host,R/'experiments/oversampling-fidelity-round3/agents/097/host.cpp',Path(c['path']),Path(__file__)]+[f for d in libs.values()for f in d.values()]
write_json(H/'LOCK.json',{'utc':plan['utc'],'files':{str(f):sha256(f)for f in locked},'plan_sha256':sha256(H/'PLAN.json')})
def digest(a):return hashlib.sha256(a.tobytes()).hexdigest()
def score(a,b):
 d=b.astype(float)-a.astype(float);neq=np.any(a.view('u4')!=b.view('u4'),axis=1);idx=np.flatnonzero(neq)
 return dict(unequal_words=int(np.count_nonzero(a.view('u4')!=b.view('u4'))),rms_error=float(rms(d)),peak_error=float(np.max(np.abs(d))),rms_dbfs=float(db(float(rms(d)))),peak_dbfs=float(db(float(np.max(np.abs(d))))),first_unequal_frame=int(idx[0])if len(idx)else None,last_unequal_frame=int(idx[-1])if len(idx)else None)
commands=[];records=[];prefix=[];parts=[];traces=[];renders=0
with audio_workspace()as work:
 for policy in libs:
  outputs={}
  for events in [False,True]:
   for block in plan['blocks']:
    for factor in plan['factors']:
     pair={}
     for mode in ['fixed','adaptive']:
      trace=work/'trace.json';cmd=[str(host),str(libs[policy][mode]),'8000',str(block),str(factor),str(int(events)),str(len(x)),str(trace),'0']
      y=render_float32(cmd,x);renders+=1;tr=json.loads(trace.read_text());assert tr['latency']==32
      commands.append({'argv':cmd,'input_sha256':digest(x),'output_sha256':digest(y),'trace':tr});pair[mode]=y
      if factor==3 and events:
       cmdp=cmd.copy();cmdp[6]=str(plan['prefix_frames']);yp=render_float32(cmdp,x[:plan['prefix_frames']]);renders+=1
       prefix.append(dict(policy=policy,block=block,mode=mode,frames=len(yp),score=score(y[:len(yp)],yp),output_sha256=digest(yp),trace=json.loads(trace.read_text())))
     row=dict(policy=policy,events=events,block=block,factor=2**factor,score=score(pair['fixed'],pair['adaptive']),hashes={m:digest(y)for m,y in pair.items()})
     if events and factor==3:
      row['interval_diagnostics']=[dict(start=a,end=b,score=score(pair['fixed'][a:b],pair['adaptive'][a:b]))for a,b in zip([0,1000,3448,5864,8248,9000],[1000,3448,5864,8248,9000,12000])]
     records.append(row);outputs[events,block,factor]=pair
  for events in [False,True]:
   for factor in plan['factors']:
    for block in [37,128,511]:
     for mode in ['fixed','adaptive']:
      parts.append(dict(policy=policy,events=events,factor=2**factor,block=block,mode=mode,score=score(outputs[events,1,factor][mode],outputs[events,block,factor][mode])))
  del outputs
write_json(H/'records.json',records);write_json(H/'commands.json',commands);write_json(H/'prefix.json',prefix);write_json(H/'partitions.json',parts)
result=dict(status='complete',worker='064',actual_canonical_name='/root/r4_swarm_coordinator/r4_new_worker_064',plan_sha256=sha256(H/'PLAN.json'),lock_sha256=sha256(H/'LOCK.json'),renders=renders,comparisons=len(records),prefix_checks=len(prefix),prefix_exact=sum(r['score']['unequal_words']==0 for r in prefix),partition_comparisons=len(parts),one_x_exact=sum(r['score']['unequal_words']==0 for r in records if r['factor']==1),one_x_total=sum(r['factor']==1 for r in records),by_condition=[dict(policy=p,events=e,comparisons=len(z:=[r for r in records if r['policy']==p and r['events']==e]),exact=sum(r['score']['unequal_words']==0 for r in z),worst_rms_dbfs=max(r['score']['rms_dbfs']for r in z),worst_peak_dbfs=max(r['score']['peak_dbfs']for r in z))for p in libs for e in [False,True]],artifacts={n:sha256(H/n)for n in ['PLAN.json','LOCK.json','records.json','commands.json','prefix.json','partitions.json']},limits=plan['limits']+['No source mutation or root candidate integration','Not yet a causal attribution: callback/control/filter/native-route hypotheses distinguished by diagnostics only','No CPU, actualMPC, ARM, listening or full-chain fidelity claim','Generated outputs only in memory; temporary traces released'])
write_json(H/'result.json',result);print(json.dumps(result,indent=2))
