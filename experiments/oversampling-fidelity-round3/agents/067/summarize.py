"""Supplemental bookkeeping; never rerenders or changes frozen gates."""
from pathlib import Path
import json
from dsp_lab.provenance import sha256,write_json
A=Path(__file__).resolve().parent;r=json.loads((A/'result.json').read_text())
all_desired=[];harmonic_imd=[];inpass=[];nocollision=[];conv=[]
for row in r['scalar_metrics']:
 for t in row['tests']:
  ds=[];folds=[]
  for d in t['components']:
   d['within_declared_guardband_passband']=d['hz']<=row['rate']*20/48
   d['colliding_labels']=[v['component']for v in t['components']if v['channel']==d['channel']and v['component']!=d['component']and abs(v['hz']-d['hz'])<1e-7]
   d['bookkeeping']='desired_frequency_bin'if d['component'].startswith('desired')else'folded_frequency_diagnostic'
   (ds if d['component'].startswith('desired')else folds).append(d)
   if not row['diagnostic_only']and d['gate_applicable']:
    all_desired.append(d);conv.append(d)
    if d['within_declared_guardband_passband']:inpass.append(d)
    if not d['colliding_labels']:nocollision.append(d)
    if d['component'].startswith(('desired_difference','desired_imd3','desired_h2'))and not d['colliding_labels']:harmonic_imd.append(d)
  t['desired_bins']=ds;t['folded_diagnostics']=folds
# These supplemental splits retain original full_failures/gates unchanged.
def stats(v):return {'tests':len(v),'passes':sum(d['pass']for d in v),'worst_abs_gain_error_db':max(abs(d['gain_error_db'])for d in v),'worst_abs_phase_error_rad':max(abs(d['phase_error_rad'])for d in v)}
r['supplemental_summary']={'all_desired':stats(all_desired),'within_declared_passband':stats(inpass),'without_label_collisions':stats(nocollision),'harmonic_imd_without_collisions':stats(harmonic_imd),'reference_components':{'worst64_128_abs_gain_error_db':max(abs(d['reference64_gain_error_db'])for d in conv),'worst64_128_abs_phase_error_rad':max(abs(d['reference64_phase_error_rad'])for d in conv)},'adaptive_vs_own_fixed':{'tests':sum(len(row['adaptive_vs_fixed'])for row in r['scalar_metrics']),'passes':sum(m['metrics']['screen_pass']for row in r['scalar_metrics']for m in row['adaptive_vs_fixed'])},'rms_improvement_over1x_db_range_domain':[min(t['rms_improvement_over1x_db']for row in r['scalar_metrics']if not row['diagnostic_only']for t in row['tests']),max(t['rms_improvement_over1x_db']for row in r['scalar_metrics']if not row['diagnostic_only']for t in row['tests'])]}
w=max(harmonic_imd,key=lambda d:abs(d['gain_error_db']));r['supplemental_summary']['worst_harmonic_imd_gain_witness']=w
r['conclusion']='Fresh BALANCED and050 fixed/adaptive paths improve whole-record error over1x on all five48/96k cases (7.38..21.67dB), yet pass0/60 complete-record strict reference screens. Desired frequency bins pass668/960; this is not an isolated harmonic energy claim. In-passband, noncolliding harmonic/IMD summaries and all failures are retained separately. All12 actual current1x observer-reconstruction checks,6 whole-record64/128convergence checks and36 adaptive-own-fixed screens pass. This supports finite clipper-level improvement over1x while falsifying blanket strict reference retention.44.1k is diagnostic only; no domain expansion, whole-chain, CPU, hardware, listening or production conclusion.'
r['limitations']+=['Some secondary bins coincide between a desired harmonic and a folded high-order product. Explicit colliding_labels are recorded and no-collision summaries are separate; alias-exclusive remains false even without a listed collision because higher-order/upstream products remain.','DC is desired output bias but not a harmonic/IMD retention proof; harmonic/IMD-only summary excludes DC and fundamentals.','Supplemental guardband passband split uses existing008 engineering end20/48 of sample rate; original prospective gates/failures are not relaxed.','Two pre-output execution attempts failed (one build timeout, one signals.tone phase keyword); final coherent phase uses a shifted shared time axis. Frozen plan/input receipts preceded every retained output.']
r['hashes']['summarize.py']=sha256(Path(__file__));r['commands'].append(['/private/tmp/fatstack-1.3-release-venv/bin/python',str(Path(__file__))]);write_json(A/'result.json',r);print(json.dumps(r['supplemental_summary'],indent=2))
