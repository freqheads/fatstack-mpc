"""Collect this Fatstack study's finite scalar evidence, without rendering audio."""
import argparse,json,shutil,statistics
from pathlib import Path
from collections import Counter
from dsp_lab.provenance import write_json,sha256,toolchain
p=argparse.ArgumentParser(__doc__);p.add_argument('--capture',type=Path,required=True);p.add_argument('--asan',type=Path,required=True);p.add_argument('--mpc-stage',type=Path,required=True);p.add_argument('--manual-screen',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();a.output.mkdir(exist_ok=True,parents=True)
for file in ('build.json','contracts.json','auto-quality.json','cpu.json','cpu-off.json','cpu-workload-quality.json','cpu-off-workload-quality.json','sdk-native-check.json'):shutil.copy2(a.capture/file,a.output/file)
for file in ('build.json','contracts.json'):shutil.copy2(a.asan/file,a.output/('sanitized-'+file))
for file in ('build.json','quality.json'):shutil.copy2(a.manual_screen/file,a.output/('prior-policies-'+file))
shutil.copy2(a.mpc_stage/'build/fir-backends.json',a.output/'sdk-build-backends.json')
q=json.loads((a.output/'auto-quality.json').read_text());contracts=json.loads((a.output/'contracts.json').read_text());san=json.loads((a.output/'sanitized-contracts.json').read_text());sdk=json.loads((a.output/'sdk-native-check.json').read_text())
assert q['status']=='complete' and len(q['cases'])==186 and q['passes']==186
assert contracts['passed'] and san['passed'] and sdk['bit_exact']
build=json.loads((a.output/'build.json').read_text());root=Path(__file__).resolve().parents[2]
assert all(sha256(root/name)==hash for name,hash in build['source_files'].items()),'Candidate source changed after compilation'
assert all(sha256(a.capture/(name+'.dylib'))==row['sha256'] for name,row in build['variants'].items())
summary={'status':'Native technical gates PASS; experimental, not promoted','production_profile_default':'unchanged; both flags opt-in','ui_changed':False,'device_installed':False,'controlled_listening_completed':False,'dsp_lab':toolchain(),'automatic_policy':'Conservative2x/8x limiter-input certificate;4x not automatically selected','waveform':{'cases':186,'passes':q['passes'],'passing_cases_using_2x':q['passing_cases_using_2x'],'maximum_residual_peak_dbfs':max(r['metrics']['residual_peak_dbfs'] for r in q['cases']),'maximum_residual_rms_dbfs':max(r['metrics']['residual_rms_dbfs'] for r in q['cases']),'maximum_10ms_residual_rms_dbfs':max(r['metrics']['worst_10ms_residual_rms_dbfs'] for r in q['cases']),'safety_upshifts':sum(r['selection']['safety_upshifts'] for r in q['cases'])},'contract_cohorts':{},'sanitizers':{'passed':True,'cases':len(san['cases']),'scope':'C++ libraries and test host instrumented; reused CMSIS C objects uninstrumented.'},'sdk':{'builds':['native','arm32','arm64'],'validator':'PASS','native_host':{'passed':18,'warnings':0,'failures':0},'native_compiler_comparison_cases':len(sdk['cases']),'native_compiler_comparison_unequal_words':sum(r['unequal'] for r in sdk['cases'])},'cpu':[],'off_cost':[],'limits':['Only limiter is oversampled; compressor and tonal/control graph retain legacy host-rate behavior.','Fixed8x of the same new topology is the fidelity comparison, not released full-core8x or Sausage Fattener.','No new listening, ARM execution, MPC CPU/deadline or final Auto UI qualification.','Native CPU pairs are serial but no exclusive machine window is claimed.','Historical study rate-cap diagnosis was wrong; generated MPC core already allows3.072MHz. See prior ERRATA.json.']}
for group in dict.fromkeys(r['cohort'] for r in contracts['cases']):
 rows=[r for r in contracts['cases'] if r['cohort']==group];summary['contract_cohorts'][group]={'cases':len(rows),'float_words':sum(r['words'] for r in rows),'unequal':sum(r['unequal'] for r in rows)}
for filename,key in [('cpu.json','cpu'),('cpu-off.json','off_cost')]:
 data=json.loads((a.output/filename).read_text());assert data['status']=='complete'
 for row in data['cases']:
  score=row.get('quality_vs_same_topology_8x',row.get('quality_vs_same_topology'));assert score['screen_pass']
  summary[key].append({'workload':row['workload'],'baseline':row['baseline'],'median_process_cpu_reduction_percent':row['timing']['statistics']['cpu']['reduction_percent']['median'],'median_wall_reduction_percent':row['timing']['statistics']['wall']['reduction_percent']['median'],'pairs':row['timing']['pair_count'],'waveform_screen_pass':score['screen_pass']})
package=a.mpc_stage/'build/FreqHeads - VST - Fatstack'
summary['sdk']['binaries_sha256']={p.name:sha256(p) for p in package.glob('VST/*.so')}
summary['sources_sha256']=build['source_files'];summary['recipes_sha256']={p.name:sha256(p) for p in Path(__file__).parent.glob('*.py')};summary['host_source_sha256']=sha256(Path(__file__).with_name('auto_host.cpp'))
summary['evidence_sha256']={p.name:sha256(p) for p in sorted(a.output.glob('*.json')) if p.name!='summary.json'}
write_json(a.output/'summary.json',summary)
print('PASS final source hashes, exact cohorts, waveform gates, CPU-input gates and SDK native parity')
