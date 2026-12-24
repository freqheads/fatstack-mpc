"""Read-only audit of existing scalar records; no rendering or CPU timings."""
import hashlib,json
from pathlib import Path
root=Path(__file__).resolve().parents[4]
def load(p):return json.loads((root/p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
base='experiments/adaptive-ceiling-swarm/'
m=load(base+'agents/079/result.json'); direct=load(base+'agents/002/measured-result.json')
cpu=load('experiments/stable-oversampling/results/cpu.json'); off=load('experiments/stable-oversampling/results/cpu-off.json')
migration={}
for factor in (1,2,4,8):
 cases=[c for c in m['cases'] if c['factor']==factor]
 migration[str(factor)]={'cases':len(cases),'exact_cases':sum(c['whole_record']['unequal_float_words']==0 for c in cases),'engineering_screen_passes':sum(c['whole_record']['screen_pass'] for c in cases),'residual_rms_dbfs_range':[min(c['whole_record']['residual_rms_dbfs'] for c in cases),max(c['whole_record']['residual_rms_dbfs'] for c in cases)],'worst_peak_dbfs':max(c['whole_record']['residual_peak_dbfs'] for c in cases)}
 assert migration[str(factor)]==m['summary'][str(factor)]
 assert all(c['whole_record']['original_frames']==c['whole_record']['compared_frames']==38400 and c['whole_record']['candidate_offset_frames']==0 for c in cases)
def med(c,clock='cpu'):return c['timing']['statistics'][clock]['reduction_percent']['median']
legacy=[{'workload':c['workload'],'baseline':c['baseline'],'median_cpu_reduction_percent':med(c),'median_wall_reduction_percent':med(c,'wall'),'quality_reference':'same topology fixed8x, including when timing baseline is released full-core8x'} for c in cpu['cases']]
direct_summary={}
for factor in ('1x','2x','4x','8x'):
 cs=[c for c in direct['cases'] if c['baseline']==factor]
 assert len(cs)==8
 direct_summary[factor]={'cases':len(cs),'median_cpu_reduction_percent_range':[min(map(med,cs)),max(map(med,cs))],'cases_detail':[{'workload':c['workload'],'block':c['block'],'median_cpu_reduction_percent':med(c)} for c in cs]}
hashes={}; binary_checks={}
for p,h in m['binaries'].items():
 binary_checks[p]={'recorded':h,'actual':sha(p)};assert h==binary_checks[p]['actual']
for p in ['experiments/stable-oversampling/README.md','experiments/stable-oversampling/DESIGN.md','experiments/stable-oversampling/results/cpu.json','experiments/stable-oversampling/results/cpu-off.json',base+'agents/079/result.json',base+'agents/002/measured-result.json',base+'agents/002/result.json','mpc-skin/plugins/Fatstack/src/LimiterIsland.h',str(Path(__file__).relative_to(root))]:hashes[p]=sha(root/p)
r={'worker_id':'088','question':'Clipping-only versus full-core topology CPU comparison must not be mislabeled fidelity-preserving','kind':'audit','status':'measured','method':'Recomputed079 migration summaries from all32 raw scalar case records; verified complete-frame/zero-offset metadata and current binary hashes; extracted unfiltered historical paired-timing medians and002 direct baseline metadata. No audio rendered or timing executed.','commands':['python3 experiments/adaptive-ceiling-swarm/agents/088/audit.py'],'source_report_hashes':hashes,'binary_hash_checks':binary_checks,'scalar_results':{'migration':migration,'historical_cpu':legacy,'direct_current_topology':direct_summary,'off_vs_released1x_median_cpu_reduction_percent_range':[min(map(med,off['cases'])),max(map(med,off['cases']))]},'direct_metadata':{k:direct[k] for k in ['platform','rate','blocks','pairs','warmup','cost_scope','topology','released_comparison','binaries']},'conclusions':['Released full-core versus clipping-only2x/4x/8x changes sound-producing topology: all24 non1x migration cases fail engineering screens; it is not a transparent optimization. Eight1x cases are exactly equal.','Historical57–82percent released8x CPU savings include topology changes. Their attached quality comparison uses clipping-only8x, not released full-core8x, so it cannot certify released8x preservation.','002 measured-result.json supplies32 direct current-topology Auto-on versus1x/2x/4x/8x cases; README/DESIGN missing-direct-comparisons statements are historical and stale relative to this measured record.002/result.json is the preparation wrapper, not the populated timing report.','Preservation versus the current fixed8x graph and processing savings do not establish quality improvement over1x, perceptual preference, or successful saved-project migration.'],'limits':['Audit of existing evidence, not independent render replication; no new CPU timing.','079 synthetic48kHz callback37 fixed-controls cohort only; cannot isolate aliasing from dynamics/control/filter changes.','Direct timings are macOS ARM64 native48kHz blocks128/511 four pairs and batch summaries; no MPC execution or callback-tail guarantee.','Off-versus-released1x is not Auto-on-versus1x.','No listening acceptance, hardware qualification, approved audibility threshold, or production promotion.']}
(root/base/'agents/088/result.json').write_text(json.dumps(r,indent=2)+'\n')
print(json.dumps({'migration':migration,'direct_ranges':{k:v['median_cpu_reduction_percent_range'] for k,v in direct_summary.items()},'historical_ranges':{b:[min(c['median_cpu_reduction_percent'] for c in legacy if c['baseline']==b),max(c['median_cpu_reduction_percent'] for c in legacy if c['baseline']==b)] for b in set(c['baseline'] for c in legacy)},'binary_checks':len(binary_checks)}))
