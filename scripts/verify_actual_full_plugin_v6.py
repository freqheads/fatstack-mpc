#!/usr/bin/env python3
"""Actual signed VST3 proof against locked fresh and legacy native recordings."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import subprocess

import numpy as np
from scipy.io import wavfile

import validate_idle_gate_regression_v5 as api
import validate_unseen_full_plugin_v6 as fresh

PROJECT=fresh.PROJECT
OUT=fresh.OUT/'actual-vst'
CANDIDATE=PROJECT/'dist/0.2.6/FATSTACK.vst3'
BASELINE=PROJECT/'dist/0.2.5/FATSTACK.vst3'


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def dump(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value,indent=2,allow_nan=False)+'\n')


def prepare():
    if (OUT/'PREPARED.json').exists():raise FileExistsError(OUT)
    fresh.check_lock();OUT.mkdir(parents=True,exist_ok=True)
    expected=json.loads((PROJECT/'measurements/refinement-v6-2026-12-15/hp-pair-own-wake/results.json').read_text())
    expected={api.key(r):r for r in expected['rows']['hp_pair_own_public_gain']}
    records=api.records();groups={};matrix=[]
    for r in records:
        key=(r['cohort'],r['run'],r['rate'],r['block'])
        groups.setdefault(key,[]).append(r)
    for index,(key,rr) in enumerate(sorted(groups.items())):
        cohort,run,rate,block=key;name=f'{index:02}-{run}'
        directory=OUT/'generated-matrix-inputs'/name;directory.mkdir(parents=True)
        cases={};inputs={}
        for r in rr:
            cases.setdefault(r['case'],{'name':r['case'],'parameters':r['parameters'],'events':r['events']})
            assert cases[r['case']]['parameters']==r['parameters'] and cases[r['case']]['events']==r['events']
            inputs.setdefault(r['probe'],r['input'])
            matrix.append({**api.describe(r),'group':name,'input':str(r['input']),
                'input_sha256':sha(r['input']),'reference':str(r['reference']),'reference_sha256':sha(r['reference']),
                'expected_audio_sha256':expected[api.key(r)]['audio_sha256'],'expected_raw':expected[api.key(r)]['raw']})
        for basename,source in inputs.items():(directory/basename).symlink_to(source)
        plan=OUT/'matrix-plans'/(name+'.json');dump(plan,{'cases':list(cases.values())})
        groups[key]={'name':name,'rate':rate,'block':block,'input':str(directory),'plan':str(plan),
            'plan_sha256':sha(plan),'cases':len(cases),'recordings':len(rr)}
    dump(OUT/'MATRIX-EXPECTED.json',{'native_source_sha256':'431d5f4838e39edb8b8137c0a046578de25eb4c29bc081546eb34538cc753dca',
        'candidate_processing_lineage':'Metadata206 plus comments only, verified by the primary fresh source lock.',
        'records':matrix,'groups':list(groups.values())})
    dump(OUT/'PREPARED.json',{'primary_frozen_before_sha256':sha(fresh.OUT/'FROZEN-BEFORE.json'),
        'fresh_native_provenance_sha256':sha(fresh.OUT/'NATIVE-PROVENANCE.json'),
        'fresh_results_sha256':sha(fresh.OUT/'RESULTS.json'),'matrix_expected_sha256':sha(OUT/'MATRIX-EXPECTED.json'),
        'scope':'243 candidate fresh +243 baseline fresh +616 candidate legacy actual VST recordings. No new reference audio or fitting.'})
    print('Preparedactualplansfor1102recordings',flush=True)


def freeze(expected_candidate):
    path=OUT/'FROZEN-BEFORE.json'
    if path.exists():raise FileExistsError(path)
    fresh.check_lock();candidate_binary=next((CANDIDATE/'Contents/MacOS').iterdir())
    baseline_binary=next((BASELINE/'Contents/MacOS').iterdir())
    assert sha(candidate_binary)==expected_candidate
    prepared=json.loads((OUT/'PREPARED.json').read_text());matrix=json.loads((OUT/'MATRIX-EXPECTED.json').read_text())
    files={str(candidate_binary):sha(candidate_binary),str(baseline_binary):sha(baseline_binary)}
    for p in (Path(__file__),OUT/'PREPARED.json',OUT/'MATRIX-EXPECTED.json',fresh.OUT/'FROZEN-BEFORE.json',
        fresh.OUT/'NATIVE-PROVENANCE.json',fresh.OUT/'RESULTS.json',PROJECT/'dist/0.2.6/SOURCE-SHA256.json',PROJECT/'dist/0.2.6/SHA256.json'):
        files[str(p)]=sha(p)
    for r in matrix['records']:
        files[r['input']]=r['input_sha256'];files[r['reference']]=r['reference_sha256']
    for group in matrix['groups']:files[group['plan']]=group['plan_sha256']
    assert all(sha(p)==digest for p,digest in files.items())
    dump(path,{'scope':prepared['scope'],'candidate_bundle':str(CANDIDATE),'baseline_bundle':str(BASELINE),
        'candidate_binary_sha256':expected_candidate,'baseline_binary_sha256':sha(baseline_binary),
        'primary_frozen_before_sha256':prepared['primary_frozen_before_sha256'],'files':files})
    print('LockedactualpluginsandexpectedoutputsbeforesignedVSTrendering',flush=True)


def check():
    pin=json.loads((OUT/'FROZEN-BEFORE.json').read_text());fresh.check_lock()
    for p,digest in pin['files'].items():assert sha(p)==digest,p
    return pin


def render():
    pin=check();primary=json.loads((fresh.OUT/'FROZEN-BEFORE.json').read_text());jobs=[]
    for label in ('baseline','candidate'):
        for suite,rate,block in fresh.run_specs():
            jobs.append({'name':f'{label}-fresh-{suite}-{rate}-b{block}','model':label,
                'input':str(fresh.OUT/f'input-{rate}'),'plan':str(fresh.OUT/f'plan-native-{"odd-" if suite=="odd" else ""}{rate}.json'),
                'rate':rate,'block':block})
    matrix=json.loads((OUT/'MATRIX-EXPECTED.json').read_text())
    for group in matrix['groups']:jobs.append({**group,'name':'candidate-matrix-'+group['name'],'model':'candidate'})
    def one(job):
        destination=OUT/'generated-renders'/job['name']
        if destination.exists():raise FileExistsError(destination)
        command=[primary['frozen_host'],'--plugin',pin[job['model']+'_bundle'],'--input',job['input'],
            '--output',str(destination),'--plan',job['plan'],'--sample-rate',str(job['rate']),'--block-size',str(job['block'])]
        log=OUT/(job['name']+'.log')
        with log.open('w') as f:subprocess.run(command,stdout=f,stderr=subprocess.STDOUT,check=True)
        return {'name':job['name'],'command':command,'outputs':{str(p.relative_to(OUT)):sha(p) for p in destination.rglob('*.wav')}}
    with ThreadPoolExecutor(max_workers=3) as pool:runs=list(pool.map(one,jobs))
    check();dump(OUT/'RENDER-PROVENANCE.json',{'frozen_before_sha256':sha(OUT/'FROZEN-BEFORE.json'),'runs':runs})
    print('RenderedactualVSTfresh486pluslegacy616',flush=True)


def verify():
    pin=check();provenance=json.loads((OUT/'RENDER-PROVENANCE.json').read_text())
    assert provenance['frozen_before_sha256']==sha(OUT/'FROZEN-BEFORE.json')
    checked=0
    for run in provenance['runs']:
        for path,digest in run['outputs'].items():assert sha(OUT/path)==digest;checked+=1
    proof=[]
    native_records=json.loads((fresh.OUT/'NATIVE-PROVENANCE.json').read_text())['records']
    fresh_results=json.loads((fresh.OUT/'RESULTS.json').read_text())
    raw_expected={(r['suite'],r['rate'],r['block'],r['case'],r['probe']):r for r in fresh_results['rows']}
    for record in native_records:
        key=(record['suite'],record['rate'],record['block'],record['case'],record['probe'])
        actual=OUT/'generated-renders'/f'{record["model"]}-fresh-{record["suite"]}-{record["rate"]}-b{record["block"]}'/record['case']/record['probe']
        rate,audio=wavfile.read(actual);assert rate==record['rate']
        digest=hashlib.sha256(audio.tobytes()).hexdigest();assert digest==record['audio_sha256'],str(actual)
        reference=fresh.OUT/f'reference-{record["suite"]}-{record["rate"]}-b{record["block"]}'/record['case']/record['probe']
        _,target=wavfile.read(reference);metric=api.metrics(audio,target)
        assert metric==raw_expected[key][record['model']],str(actual)
        proof.append({'cohort':'fresh','model':record['model'],**{k:record[k] for k in ('suite','rate','block','case','probe')},
            'actual_audio_sha256':digest,'expected_audio_sha256':record['audio_sha256'],'actual_file_sha256':sha(actual),
            'audio_bytes_equal':True,'raw_metrics_equal':True})
    matrix=json.loads((OUT/'MATRIX-EXPECTED.json').read_text())
    for record in matrix['records']:
        path=OUT/'generated-renders'/('candidate-matrix-'+record['group'])/record['case']/record['probe']
        rate,audio=wavfile.read(path);assert rate==record['rate']
        digest=hashlib.sha256(audio.tobytes()).hexdigest();assert digest==record['expected_audio_sha256'],str(path)
        _,target=wavfile.read(record['reference']);metric=api.metrics(audio,target)
        assert metric==record['expected_raw'],str(path)
        proof.append({'cohort':'legacy','model':'candidate',**{k:record[k] for k in ('run','rate','block','case','probe')},
            'actual_audio_sha256':digest,'expected_audio_sha256':record['expected_audio_sha256'],
            'actual_file_sha256':sha(path),'audio_bytes_equal':True,'raw_metrics_equal':True})
    check();assert len(proof)==checked==1102
    dump(OUT/'PROOF.json',{'frozen_before_sha256':sha(OUT/'FROZEN-BEFORE.json'),
        'candidate_binary_sha256':pin['candidate_binary_sha256'],'baseline_binary_sha256':pin['baseline_binary_sha256'],
        'exact_audio_and_raw_metric_matches':len(proof),'fresh_candidate_matches':243,'fresh_baseline_matches':243,
        'legacy_candidate_matches':616,'proof':proof,
        'limitation':'Actual VST/native equality transfers the frozen comparison metrics to these artifacts. It does not establish equality to the reference plugin.'})
    print('Verifiedall1102actualVSTrecordings: audiobytesandrawmetricsequal',flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('command',choices=('prepare','freeze','render','verify'));p.add_argument('--candidate-sha256');a=p.parse_args()
    if a.command=='prepare':prepare()
    elif a.command=='freeze':freeze(a.candidate_sha256)
    elif a.command=='render':render()
    else:verify()


if __name__=='__main__':main()
