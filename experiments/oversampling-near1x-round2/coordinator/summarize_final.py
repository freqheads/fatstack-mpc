"""Fatstack round-two report of complete retained native comparisons only."""
import json
from pathlib import Path
from statistics import median
from dsp_lab.provenance import sha256, write_json
HERE = Path(__file__).resolve().parent
OUT = HERE / 'results'

def main():
    reports = {}
    for stem in ('tournament-cpu', 'tournament-quality', 'final-matrix-cpu', 'final-matrix-quality'):
        p = OUT / (stem + '.json')
        j = json.loads(p.read_text())
        assert j['status'] == 'complete', (stem, j['status'])
        assert all(sha256(Path(v['path'])) == v['sha256'] for v in j['binaries'].values()), stem
        reports[stem] = j
    cpu = reports['final-matrix-cpu']['cases']
    assert len(cpu) == 400 and all(r['timing']['pair_count'] == 4 for r in cpu)
    assert len(reports['final-matrix-quality']['cases']) == 80
    assert len(reports['tournament-quality']['cases']) == 110
    assert all(r['metrics']['screen_pass'] for s in ('tournament-quality', 'final-matrix-quality') for r in reports[s]['cases'])
    rows = []
    for name in ('output_copy', 'uniform_clip'):
        for ceiling in ('1x', '2x', '4x', '8x'):
            for baseline in ('released1x', '1x', '2x', '4x', '8x'):
                for workload in ('quiet_bass', 'busy_transients', 'quiet_to_hot', 'silence_wake', 'mono_hot'):
                    matches = [r for r in cpu if (r['candidate'],r['ceiling'],r['baseline'],r['workload']) == (name,ceiling,baseline,workload)]
                    assert sorted(r['block'] for r in matches) == [128,511]
                    rows.append({'candidate':name,'ceiling':ceiling,'baseline':baseline,'workload':workload,
                        'median_of_block_pair_medians':median(median(r['cpu_ratios']) for r in matches),
                        'blocks':[{'block':r['block'],'pair_median_ratio':median(r['cpu_ratios']),
                                   'pair_minimum_ratio':min(r['cpu_ratios']),'pair_maximum_ratio':max(r['cpu_ratios'])}for r in matches]})
    callbacks=json.loads((OUT/'callback-final.json').read_text())
    assert callbacks['status']=='measured' and len(callbacks['cases'])==7
    callback_rows={}
    for name,r in callbacks['cases'].items():
        assert sha256(Path(r['raw_path']))==r['raw_sha256']
        callback_rows[name]={'p99_wall_microseconds':r['wall_seconds']['p99']*1e6,'max_wall_microseconds':r['wall_seconds']['max']*1e6,
            'engineering_screen_vs_fixed8':r['measured_window_vs_fixed8']['screen_pass']}
    off=[r for r in reports['final-matrix-quality']['cases']if r['ceiling']=='1x']
    assert len(off)==20 and all(r['metrics']['unequal_float_words']==0 for r in off)
    summary={'status':'complete','native_only':True,'timing_pairs':1600,'direct_cpu_comparisons':400,
       'same_factor_preservation':{'tournament':{'pass':110,'total':110},'final_matrix':{'pass':80,'total':80},'off_exact_records':20,
          'scope':'Reused overlapping diagnostic inputs, not independent listening examples or quality-over1x proof.'},
       'aggregation':'Median of per-block pair medians across blocks128/511. All four pairs retained; no pair rejection or overhead subtraction.',
       'fixed_baseline_scope':'1x/2x/4x/8x use earlier F64 limiter-island implementation. released1x is actual released plugin. These fixed paths are NOT kernel-matched new fixed backends or released full-core oversampling factors; savings combine backend and controller changes.',
       'cpu_rows':rows,'callback_rows':callback_rows,
       'quality_over1x':'Not established consistently; agents/086/result.json retains three adverse profiles and one improved profile against qualified clipper projection.',
       'decision':'Do not promote. Keep current product defaults, state and pins.',
       'limits':['Native Apple ARM64 macOS48k, fixed selected ceilings; no actual MPC execution/listening or general deadline claim.',
                 'Finalist selection is exploratory on the tournament inputs; fixtures reused from previous study.',
                 'Observed callback tails are single serial captures, not paired speed claims or hardware maxima.',
                 'No numeric near1x CPU cutoff or hearing threshold approved.',
                 'Shared integration/compiled-out builds and block-size/handover/reference limitations remain; see README and workers058/081/086/087.'],
       'report_hashes':{p.name:sha256(p)for p in [OUT/(s+'.json')for s in reports]+[OUT/'callback-final.json']},
       'recipe_sha256':sha256(Path(__file__))}
    write_json(OUT/'final-summary.json',summary)
    lines=['# Native CPU results','',summary['aggregation'],'',summary['fixed_baseline_scope'],'',
      '48 kHz; whole callback cost including controller, histories, replay, fades and dispatch; setup excluded. Each row below is against released1×. These are CPU ratios, not MPC utilization percentages.','',
      '| Candidate / ceiling | Quiet bass | Busy transients | Quiet to hot | Silence/wake | Mono hot |','| --- | ---: | ---: | ---: | ---: | ---: |']
    for name in ('output_copy','uniform_clip'):
        for cap in ('1x','2x','4x','8x'):
            values=[r['median_of_block_pair_medians']for r in rows if r['candidate']==name and r['ceiling']==cap and r['baseline']=='released1x']
            lines.append('| '+name+' / '+cap+' | '+' | '.join(f'{v:.3f}×'for v in values)+' |')
    lines+=['','The JSON retains every fixed-factor comparison, per-block medians and pair minima/maxima. The two finalists were selected by the tournament aggregate, with all five profiles and both block sizes weighted equally. Differences this small do not establish a universally fastest candidate.','',
      'All 110 tournament and 80 final same-factor screens pass; the cohorts overlap. Twenty 1× records are word-exact to the same-topology fixed baseline. This does not establish fidelity improvement over 1×. The [long-reference comparison](../agents/086/result.json) remains adverse on three profiles.','',
      '## Observed callback tails','',
      '| Candidate | p99 wall, µs | Observed max wall, µs |','| --- | ---: | ---: |']
    for name,r in callback_rows.items():lines.append(f"| {name} | {r['p99_wall_microseconds']:.2f} | {r['max_wall_microseconds']:.2f} |")
    lines+=['','Seven serial captures of 1500 callbacks at 128 frames, using the same continuous warmup/schedule. Raw local vectors are hashed; disposable output audio was removed. One capture per library is not paired speed evidence or an MPC deadline guarantee. Fixed1 is a cost baseline and is intentionally not required to match fixed8. Earlier six-library tails remain in callback-final-first.json.','',
      '### Retained records','',
      '[Final summary](results/final-summary.json) · [All 400 paired comparisons](results/final-matrix-cpu.json) · [80 preservation records](results/final-matrix-quality.json) · [Tournament pairs](results/tournament-cpu.json) · [Tournament ranking](results/tournament-ranking.json) · [Callback tails](results/callback-final.json)','']
    (HERE/'CPU_RESULTS.md').write_text('\n'.join(lines))
    print('PASS: complete reports,400direct comparisons,80/80screens,20Offexact,7callback vectors and current binary hashes')

if __name__=='__main__':main()
