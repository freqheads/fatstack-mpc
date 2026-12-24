"""FATSTACK round-four retained-record acceptance assertions; no audio or clocks."""
from pathlib import Path
import copy,json
from dsp_lab.provenance import sha256,write_json
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
C=HERE.parents[1]/'coordinator'
EVENTS=[0,97,1023,4097,8191,12001,16003,20011,24001,28001]
def complete_metric(m):
 assert m['original_frames']==m['compared_frames']
 assert m['candidate_offset_frames']==0 and m['normalization']=='none'
 assert m['float_words']==2*m['original_frames']
 assert len(m['reference']['dc_per_channel'])==len(m['candidate']['dc_per_channel'])==2

def complete_handover(c):
 assert c['events']['frames']==32003
 assert [e['sample'] for e in c['events']['events']]==EVENTS
 assert all(e['reported_latency']==32 for e in c['events']['events'])
 assert c['trace_matches']
 assert all(len(c['hashes'][k])==64 for k in ['control','candidate','prefix'])
 assert c['nonfinite_output_words']==c['nonfinite_control_words']==0

def rejected(fn,x):
 try:fn(x)
 except AssertionError:return True
 return False

reports={n:json.loads((C/'results'/f'{n}.json').read_text()) for n in ['handover','handover-planned','noise-handover','noise-holds','prospective-host']}
scalars={}
for n in ['handover','handover-planned','noise-handover']:
 cs=reports[n]['cases']
 for c in cs:complete_handover(c)
 scalars[n]={'cases':len(cs),'full_word_exact':sum(c['unequal_words']==0 for c in cs),'prefix_exact':sum(c['prefix_unequal_words']==0 for c in cs),'nonfinite_output_words':sum(c['nonfinite_output_words'] for c in cs),'rates':sorted({c['rate'] for c in cs}),'callbacks':sorted({c['callback'] for c in cs}),'profiles':sorted({c['profile'] for c in cs})}
d=reports['noise-holds']
for c in d['cases']+d['tail_cases']:complete_metric(c['metrics'])
scalars['noise-holds']={'cases':len(d['cases']),'complete_stereo_metric_records':len(d['cases'])+len(d['tail_cases']),'screen_pass':sum(c['metrics']['screen_pass'] for c in d['cases']),'exact':sum(c['metrics']['unequal_float_words']==0 for c in d['cases']),'tail_cases':len(d['tail_cases']),'tail_word_exact':sum(c['tail_unequal_words']==0 for c in d['tail_cases'])}
p=reports['prospective-host']
assert p['wrong_readback']['exit']!=0 and p['wrong_readback']['stdout_bytes']==0
assert all(abs(c['trace']['normalized_initial'][0]*36-24)<1e-5 for c in p['fake_cases']+p['actual_cases'])
scalars['prospective-host']=p['summary']
negative={}
m=copy.deepcopy(d['cases'][0]['metrics']);m['compared_frames']-=408; m['float_words']-=816
negative['dropped_tail_rejected']=rejected(complete_metric,m)
m=copy.deepcopy(d['cases'][0]['metrics']);m['reference']['dc_per_channel']=m['reference']['dc_per_channel'][:1]
negative['mono_only_rejected']=rejected(complete_metric,m)
c=copy.deepcopy(reports['noise-handover']['cases'][0]);c['events']['events']=[e for e in c['events']['events'] if e['sample']!=20011]
negative['dropped_20011_event_rejected']=rejected(complete_handover,c)
c=copy.deepcopy(reports['noise-handover']['cases'][0]);c['events']['frames']=28001
negative['prefix_as_full_rejected']=rejected(complete_handover,c)
assert all(negative.values())
files=[C/'handover_host.cpp',C/'prospective_host.cpp',C/'qualify_handover_noise.py',C/'qualify_handover_planned.py',C/'noise_holds.py',C/'results/output-trim-host-correction.json',C/'results/host-source-correction.json',C/'handover-plan.json',C/'handover-planned-plan.json',C/'noise-handover-plan.json',C/'noise-holds-plan.json',C/'prospective-host-plan.json']+[C/'results'/f'{n}.json' for n in reports]
source=Path('/private/tmp/fatstack-r4-transparency-holds/support/src/Fatstack.cpp')
assert '"Output", -24, 12, 0' in source.read_text()
files += [source,Path(__file__)]
result={'worker_id':'086','status':'complete_with_limits','method':'Source and retained scalar-record audit only; no matrix rerender, timing, audio corpus, device or production changes. Plugin-specific assertions compose DSP Lab provenance.','commands':['/private/tmp/fatstack-1.3-release-venv/bin/python experiments/oversampling-efficiency-round4/agents/086/audit.py'],'scalars':scalars,'negative_controls':negative,'physical_controls':{'actual_output_mapping_db':'-24 + 36*normalized','handover_initial_and_restore_db':-6,'handover_intermediate_db':1.2,'prospective_initial_output_db':0,'prospective_readback':'all 7 initial normalized values checked in host; Color events checked; wrong readback rejected before output','handover_readback_limit':'Only factor readback and latency checked; Color/Output physical values are source-derived, not independently read back in handover traces.'},'schedule':{'frames':32003,'factor_event_samples':EVENTS,'factor_sequence':[1,8,1,4,2,8,1,4,8,1],'sample_rate_events':{'8191':44100,'16003':96000,'24001':8000,'28001':'restore requested rate'},'suspend_resume_sample':12001,'color_output_event':20011,'prefixes':{'earlier':20011,'latest_noise':28001},'silence_tail':'driven and nonfinite fixture left/right zero from 25000; stereo-divergence adds positive subnormal left at 29000:29010; quiet-native continues tone, so not every profile is a silent-tail fixture','clamp':'support source clamps finite sample rate to 8000..384000, nonfinite ->44100; retained handover schedule only exercises in-range finite rates, so not a clamp-boundary validation','reset':'effMainsChanged suspend/resume at 12001; no evidence that this clears every DSP state; no separate reset call established by these records'},'gaps':['No retained audio arrays were rerendered or byte-rehashed; hashes are retained evidence, not new capture verification.','Full stereo complete frame counts and score policy verified from retained metadata and recipe; hashes alone cannot independently establish sample contents.','Noise-handover latest full outputs are not exact except 16/256; prefix equality is causal consistency, not complete preservation or fidelity.','No approved audibility threshold, listening, MPC/ARM runtime, timing or hardware acceptance claimed.','Original 8 kHz Color, 44.1 kHz startup and high-frequency response failures remain; these source/metadata audits do not erase them.'],'sha256':{str(f):sha256(f) for f in files},'jobs_remaining':False}
write_json(HERE/'result.json',result)
print(json.dumps({'scalars':scalars,'negative_controls':negative,'jobs_remaining':False},indent=2))
