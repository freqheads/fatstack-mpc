"""Independent, campaign-specific verification of retained round-three timings."""
from pathlib import Path
import json, statistics, math, gzip, hashlib
from datetime import datetime, timezone
import numpy as np
from dsp_lab.provenance import sha256, write_json
BASE=Path(__file__).resolve().parents[2]
OWN=Path(__file__).resolve().parent
SUMMARY=BASE/'coordinator/results/final-summary.json'

def key(row):
    return tuple(row[k] for k in ('candidate','workload','block','ceiling','baseline'))

def main():
    summary=json.loads(SUMMARY.read_text()); checked=[]; max_error=0.; totals=[0,0]
    sources={str(SUMMARY.relative_to(BASE)):sha256(SUMMARY)}
    archive_receipt=BASE/'coordinator/results/scalar-archives.json'
    archives=json.loads(archive_receipt.read_text()); archived={}
    for entry in archives['entries']:
        path=BASE.parents[1]/entry['archive']
        assert sha256(path)==entry['archive_sha256']
        content=gzip.decompress(path.read_bytes())
        assert hashlib.sha256(content).hexdigest()==entry['decompressed_sha256']==entry['source_sha256']
        archived[entry['source']]=content
    sources[str(archive_receipt.relative_to(BASE))]=sha256(archive_receipt)
    for name in ('cost-scope','derived-audio-cleanup'):
        path=BASE/f'coordinator/results/{name}.json';sources[str(path.relative_to(BASE))]=sha256(path)
    for phase in ('tournament','matrix','fresh'):
        cpu=BASE/f'coordinator/results/final-{phase}-cpu.json'
        quality=BASE/f'coordinator/results/final-{phase}-quality.json'
        j=json.loads(cpu.read_text()); q=json.loads(quality.read_text())
        for artifact in j['binaries'].values():
            assert sha256(artifact['path'])==artifact['sha256']
        report=next(m for m in summary['matrices'] if Path(m['cpu_path']).parent.name.endswith('-'+phase))
        assert sha256(cpu)==report['cpu_sha256']
        if Path(report['cpu_path']).exists():assert sha256(cpu)==sha256(report['cpu_path'])
        assert sha256(quality)==report['quality_sha256']
        if Path(report['quality_path']).exists():assert sha256(quality)==sha256(report['quality_path'])
        expected={key(r):r for r in report['rows']}
        assert len(expected)==len(j['cases'])==report['comparison_count']
        phase_pairs=0
        for case in j['cases']:
            pairs=case['timing']['pairs']; ratios=[]
            assert len(pairs)==case['timing']['pair_count']
            for pair in pairs:
                a,b=pair['reference'],pair['candidate']; meta=pair['metadata']
                assert a['iterations']==b['iterations'] and a['iterations']>0
                ratios.append((b['cpu_seconds']/b['iterations'])/(a['cpu_seconds']/a['iterations']))
                ccmd=meta['candidate_command']; rcmd=meta['reference_command']
                assert ccmd[2]==j['binaries'][case['candidate']]['path']
                assert int(ccmd[8])==int(math.log2(int(case['ceiling'][:-1])))
                if case['baseline']=='released1x':
                    assert rcmd[2]==j['binaries']['released']['path'] and int(rcmd[8])==0
                else:
                    assert rcmd[2]==j['candidate_fixed_mapping'][case['candidate']]
                    assert int(rcmd[8])==int(math.log2(int(case['baseline'][:-1])))
                assert ccmd[3:8]==rcmd[3:8] and ccmd[9:]==rcmd[9:]
            expected_row=expected[key(case)]; median=statistics.median(ratios)
            error=abs(median-expected_row['paired_cpu_ratio_median']); max_error=max(error,max_error)
            assert error<1e-12
            assert abs(min(ratios)-expected_row['paired_cpu_ratio_min'])<1e-12
            assert abs(max(ratios)-expected_row['paired_cpu_ratio_max'])<1e-12
            checked.append(dict(zip(('candidate','workload','block','ceiling','baseline'),key(case)),phase=phase,median=median,min=min(ratios),max=max(ratios)))
            phase_pairs+=len(pairs)
        assert phase_pairs==report['pair_count']
        assert len(q['cases'])==report['quality_record_count']
        assert sum(bool(r['metrics']['screen_pass']) for r in q['cases'])==report['quality_screen_pass_count']
        sources[str(cpu.relative_to(BASE))]=sha256(cpu);sources[str(quality.relative_to(BASE))]=sha256(quality)
        totals[0]+=len(j['cases']);totals[1]+=phase_pairs
    assert totals==[580,2140] and summary['comparison_count']==580 and summary['pair_count']==2140
    tails=[]
    for block in (128,511):
        p=BASE/f'coordinator/results/final-tails{block}.json';j=json.loads(p.read_text());sources[str(p.relative_to(BASE))]=sha256(p)
        for name,case in j['cases'].items():
            raw=Path(case['raw_path']);content=archived[case['raw_path']]
            assert hashlib.sha256(content).hexdigest()==case['raw_sha256']
            if raw.exists():assert sha256(raw)==case['raw_sha256']
            rows=[json.loads(s) for s in content.splitlines()];assert len(rows)==3000
            for domain in ('wall','cpu'):
                vals=np.array([r[domain+'_seconds']for r in rows]);assert np.isfinite(vals).all() and (vals>=0).all()
                for field,q in [('p50',50),('p95',95),('p99',99)]:
                    assert abs(float(np.percentile(vals,q))-case[domain+'_seconds'][field])<1e-12
                assert abs(float(vals.max())-case[domain+'_seconds']['max'])<1e-12
            tails.append({'block':block,'library':name,'callbacks':len(rows),'raw_sha256':case['raw_sha256'],'observed_wall_max_seconds':case['wall_seconds']['max']})
    launch=json.loads((OWN/'launches.json').read_text())['launches']; assert len(launch)==99
    assert len({r['worker_id']for r in launch})==len({r['canonical_agent_name']for r in launch})==99
    assert all(r['status']=='completed'for r in launch)
    result={'status':'passed_independent_retained_record_checks','generated_utc':datetime.now(timezone.utc).isoformat(),'method':'Recompute individual paired native host-processing CPU ratios directly from raw per-pair seconds/iterations; verify all580 summaries,2140 pair baselines/factors/controls, archive/raw hashes, quality counts and30000callback quantiles. No timing or DSP rendering.','comparison_count':totals[0],'pair_count':totals[1],'max_summary_median_absolute_error':max_error,'tail_record_count':sum(r['callbacks']for r in tails),'verified_lossless_scalar_archives':len(archives['entries']),'source_hashes':sources,'rows':checked,'tails':tails,'scope':'Clock includes host input deinterleave, peak scan, mode accounting and plugin processReplacing; output interleave excluded. No overhead subtraction. These are native host-processing ratios, not pure plugin cycles or application/UI cost.','acceptance':'Promotion not established: numerical reference and preservation failures, broad CPU overhead and unqualified MPC/listening/arithmetic/state gates remain.','limits':['Median of paired ratios, not ratio of medians; min/max are retained observations, not confidence or audibility bounds.','Repeated baselines/cohorts are not independent experiments or votes.','Callback quantiles are single captures, not paired comparative speed or target WCET.','This verifier checks retained scalar receipts; it does not retroactively close historical source/compiler/system/runtime provenance.']}
    write_json(OWN/'final-review.json',result)
    for candidate in ('post_balanced','post_contiguous'):
        print(candidate)
        for workload in ('quiet_bass','busy_transients','quiet_to_hot','silence_wake','mono_hot'):
            rows=[r for r in checked if r['phase']=='matrix' and r['candidate']==candidate and r['workload']==workload and r['ceiling']=='8x' and r['baseline']=='released1x']
            print(workload,[(r['block'],round(r['median'],6))for r in rows])
        rows=[r for r in checked if r['phase']=='fresh'and r['candidate']==candidate and r['baseline']=='released1x']
        print('fresh8x range',min(r['median']for r in rows),max(r['median']for r in rows))
    print('verified',totals,'tail records',sum(r['callbacks']for r in tails),'maxmedianerror',max_error)

if __name__=='__main__':main()
