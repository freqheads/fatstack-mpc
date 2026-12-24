"""Summarize this frozen Fatstack policy study; does not execute or fit audio."""
import argparse,json,statistics,shutil
from pathlib import Path
from dsp_lab.provenance import write_json,sha256

p=argparse.ArgumentParser(__doc__);p.add_argument('capture',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args();a.output.mkdir(exist_ok=True,parents=True)
q=json.loads((a.capture/'quality.json').read_text());cpu=json.loads((a.capture/'cpu.json').read_text());diag=json.loads((a.capture/'diagnostics.json').read_text())
assert q['status']==cpu['status']==diag['status']=='complete'
summary={'decision':'NOT QUALIFIED: do not replace the released selector','metrics_are_engineering_screens_not_hearing_thresholds':True,'comparison_cases':len(q['cases']),'valid_higher_rate_baseline_host_rates':[44100,48000,96000],'baseline_rate_cap_limit':{'host_rate':96000,'requested_8x_rate':768000,'generated_mpc_core_processing_rate_cap':3072000,'interpretation':'Within generated MPC core cap; original canonical-core diagnosis was wrong. See ERRATA.json.'},'quality':{},'cpu':{},'production_changes':False,'device_execution':False,'controlled_listening':False}
for policy in ('color','spectral','combined'):
 rows=[r for r in q['cases'] if r['policy']==policy and r['rate'] in (44100,48000,96000)]
 used_lower=lambda r:sum(r['selection']['mode_frames'][1:3])>0
 summary['quality'][policy]={'cases':len(rows),'passes':sum(r['metrics']['screen_pass'] for r in rows),'cases_using_lower_factor':sum(used_lower(r) for r in rows),'passes_using_lower_factor':sum(r['metrics']['screen_pass'] and used_lower(r) for r in rows),'maximum_actual_switch_count':max(r['selection']['switches'] for r in rows)}
for policy in ('2x','4x','color','spectral','combined'):
 rows=[r for r in cpu['cases'] if r['policy']==policy];values=[r['paired']['statistics']['cpu']['reduction_percent']['median'] for r in rows]
 summary['cpu'][policy]={'source':'four native 48kHz/128-frame scenarios, four alternating pairs per scenario','min_scenario_median_reduction_percent':min(values),'median_of_scenario_medians_percent':statistics.median(values),'max_scenario_median_reduction_percent':max(values),'qualifying_fidelity_cases_using_lower_factor':0}
summary['repeatability_float_words']=sum(r['float_words'] for r in diag['repeatability']);summary['repeatability_unequal_words']=sum(r['unequal'] for r in diag['repeatability'])
summary['audit_schema_latency_cases']=diag['audit']['control_schema_latency_cases']
for name in ('build.json','quality.json','cpu.json','diagnostics.json'):shutil.copy2(a.capture/name,a.output/name)
summary['capture_sha256']={name:sha256(a.output/name) for name in ('build.json','quality.json','cpu.json','diagnostics.json')}
summary['recipe_provenance']={'quality_recipe_sha256':json.loads((a.capture/'build.json').read_text())['recipe_sha256'],'final_recipe_sha256':sha256(Path(__file__).with_name('run_study.py')),'change_between_quality_and_final_cpu':'Only CPU pair metadata key candidate -> policy, avoiding overwrite of the candidate sample; no detector, fixture or gate changes. First CPU summary aborted before any retained statistics.'}
write_json(a.output/'summary.json',summary)
print(json.dumps(summary,indent=2))
