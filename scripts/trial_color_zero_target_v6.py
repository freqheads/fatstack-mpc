#!/usr/bin/env python3
"""One bounded private hypothesis: remove the Color gain-zero identity shortcut."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import ctypes
import difflib
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import csv

import numpy as np
from scipy.io import wavfile

import validate_idle_gate_regression_v5 as api

PROJECT=Path(__file__).resolve().parents[1]
ROOT=PROJECT/'measurements/refinement-v6-2026-12-15'
OUT=ROOT/'color-zero-target-whole-path'
PAIR=ROOT/'hp-pair-own-wake/hp_pair_own_public_gain.cpp'
OLD=ROOT/'color-ramp-whole-path/paired_hp_colour_ramp.cpp'
PAIR_SHA='431d5f4838e39edb8b8137c0a046578de25eb4c29bc081546eb34538cc753dca'
OLD_SHA='3d5e852e5994944d3307d44ba8de03ee5f21d170c8abce1b2c75ed9d810f9fcc'
SHORTCUT='        if(gainDb==0.f) return {1,0,0,0,0};\n'
MODELS=('baseline_hp_pair','old_identity_ramp','zero_gain_rbj_ramp')
PREFLIGHT=r'''
#include "mpc_plugin.h"
#undef MPC_PLUGIN_ENTRY
#define MPC_PLUGIN_ENTRY(PluginClass)
#include "model.cpp"
extern "C" void target(double rate,float* out) {
 auto c=MeasuredColourRamp::calculate(rate,40.f,0.f);for(int k=0;k<5;++k)out[k]=c[k];
}
extern "C" void ramp(double rate,double* out) {
 MeasuredColourRamp state;
 for(int n=0;n<33;++n){auto c=state.sample(rate,40.f,0.f,unsigned(n&31),false);
  out[n*5]=c.b0;out[n*5+1]=c.b1;out[n*5+2]=c.b2;out[n*5+3]=c.a1;out[n*5+4]=c.a2;}
}
'''


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def dump(path,value):path.write_text(json.dumps(value,indent=2,allow_nan=False)+'\n')


def stability(coeff):
    _,_,_,a1,a2=map(float,coeff);roots=np.roots([1.,a1,a2]);jury=[1+a1+a2,1-a1+a2,1-a2]
    return {'maximum_pole_radius':float(np.max(abs(roots))),'jury_conditions':jury,
        'strictly_stable':bool(np.max(abs(roots))<1 and min(jury)>0)}


def prepare():
    if (OUT/'DECLARATION.json').exists():raise FileExistsError(OUT)
    assert sha(PAIR)==PAIR_SHA and sha(OLD)==OLD_SHA
    prior_sources=[]
    for path in ROOT.rglob('*.cpp'):
        text=path.read_text()
        if 'struct MeasuredColourRamp' in text:
            prior_sources.append({'path':str(path.relative_to(PROJECT)),'sha256':sha(path),
                'contains_original_shortcut':SHORTCUT.strip() in text})
    assert all(r['contains_original_shortcut'] for r in prior_sources),'Exact no-shortcut hypothesis may already exist; stop instead of repeating.'
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/'baseline_hp_pair.cpp').write_bytes(PAIR.read_bytes())
    (OUT/'old_identity_ramp.cpp').write_bytes(OLD.read_bytes())
    original=OLD.read_text();assert original.count(SHORTCUT)==1
    changed=original.replace(SHORTCUT,'')
    (OUT/'zero_gain_rbj_ramp.cpp').write_text(changed)
    patch=''.join(difflib.unified_diff(original.splitlines(True),changed.splitlines(True),
        fromfile='old_identity_ramp.cpp',tofile='zero_gain_rbj_ramp.cpp'))
    (OUT/'only-change.patch').write_text(patch)
    # Non-audio preflight: evaluate only C0 target and its literal first32-add
    # coefficient path, at the three already identified rates. No target grid.
    build=OUT/'generated-preflight';build.mkdir()
    (build/'model.cpp').write_text(changed);(build/'bridge.cpp').write_text(PREFLIGHT)
    (build/'FastApproxMath.h').write_bytes((PROJECT/'plugins/Fatstack/src/FastApproxMath.h').read_bytes())
    library=build/'coefficients.dylib'
    command=['clang++','-std=c++17','-O3','-shared','-dynamiclib','-isystem',
        '/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1',
        '-I'+str(PROJECT.parent/'mpc-plugin-builder-sdk/framework'),str(build/'bridge.cpp'),'-o',str(library)]
    subprocess.run(command,check=True);lib=ctypes.CDLL(str(library))
    f32=np.ctypeslib.ndpointer(np.float32,flags='C_CONTIGUOUS');f64=np.ctypeslib.ndpointer(np.float64,flags='C_CONTIGUOUS')
    lib.target.argtypes=[ctypes.c_double,f32];lib.ramp.argtypes=[ctypes.c_double,f64]
    targets=[]
    for rate in (44100,48000,96000):
        target=np.empty(5,np.float32);curve=np.empty((33,5),np.float64);lib.target(rate,target);lib.ramp(rate,curve)
        states=[stability(c) for c in curve];target_state=stability(target)
        targets.append({'rate':rate,'C0_target':target.astype(float).tolist(),'C0_target_float_bits':[f'0x{int(x):08x}' for x in target.view(np.uint32)],
            'non_identity_coefficient_vector':not bool(np.array_equal(target,np.array([1,0,0,0,0],np.float32))),
            'numerator_equals_denominator_coefficients':bool(target[0]==1 and target[1]==target[3] and target[2]==target[4]),
            'target_stability':target_state,'literal_first32_addition_path_stable':all(s['strictly_stable'] for s in states),
            'minimum_jury_margin_over33_records':min(min(s['jury_conditions']) for s in states),
            'maximum_pole_radius_over33_records':max(s['maximum_pole_radius'] for s in states)})
    assert all(r['non_identity_coefficient_vector'] and r['target_stability']['strictly_stable'] and r['literal_first32_addition_path_stable'] for r in targets)
    dump(OUT/'C0-PREFLIGHT.json',{'scope':'Coefficient-only preflight; no audio validation/output. Three fixed C0 targets, no fit/grid. Global stability across every possible control history is not established.',
        'compile_command':command,'preflight_library_sha256':sha(library),'rates':targets})
    records=api.records();assert len(records)==616
    dependencies=[Path(__file__),PROJECT/'scripts/validate_idle_gate_regression_v5.py',
        PROJECT/'plugins/Fatstack/src/FastApproxMath.h',ROOT/'hp-pair-own-wake/results.json',
        ROOT/'color-ramp-whole-path/results.json',ROOT/'color-ramp-whole-path/DECLARATION.json',
        ROOT/'color-b0-boundaries/README.md',ROOT/'color-b0-boundaries/RESULTS.json']
    files={str(p):sha(p) for p in dependencies}
    for r in records:
        for key in ('input','reference','manifest'):files[str(r[key])]=sha(r[key])
    protected=[PROJECT/'plugins/Fatstack/src/Fatstack.cpp',PROJECT/'mpc-skin/plugins/Fatstack/src/Fatstack.cpp',
        PROJECT/'dist/0.2.6/FATSTACK.vst3/Contents/MacOS/FATSTACK']
    protected_hashes={str(p):sha(p) for p in protected}
    declaration={'scope':'One private one-line hypothesis, existing616 selection data only. No isolated/fresh-data expansion, fitting, product promotion or new reference audio.',
        'models':list(MODELS),'only_change':'Remove gainDb==0 identity-coefficient early return; keep BW1.893, public math, float state/FMA, control smoothing, first-wake and phase1 coefficient ramp unchanged.',
        'prior_exact_hypothesis_scan':prior_sources,'preflight_sha256':sha(OUT/'C0-PREFLIGHT.json'),
        'phase_evidence':'Existing down-b0 boundary report observes increment changes at33/65/97; existing source emits old current then adds, so no phase change is made.',
        'strict_gate':'For each matrix/reused108 cohort and44100/48000/96000 rate: lower mean complete and post500ms RMS; no cohort/rate complete max increase above1e-6. Report gate against HPpair431d and originalv025 frozen metrics; retain every strict case regression.',
        'stability_limit':'Preflight establishes only fixedC0 and first32-add target path stability; every rendered audio output must also remain finite.',
        'sources':{name:sha(OUT/(name+'.cpp')) for name in MODELS},'dependencies':files,'protected_sources_artifacts':protected_hashes}
    dump(OUT/'DECLARATION.json',declaration)
    print(json.dumps({'C0_targets':targets,'frozen_models':declaration['sources']},indent=2),flush=True)


def check():
    lock=json.loads((OUT/'DECLARATION.json').read_text())
    for name,digest in lock['sources'].items():assert sha(OUT/(name+'.cpp'))==digest,name
    for p,digest in lock['dependencies'].items():assert sha(p)==digest,p
    for p,digest in lock['protected_sources_artifacts'].items():assert sha(p)==digest,p
    assert sha(OUT/'C0-PREFLIGHT.json')==lock['preflight_sha256']
    return lock


def summary(rows):
    result=[]
    for cohort in (None,'matrix','reused108'):
        for rate in (None,44100,48000,96000):
            selected=[r for r in rows if not r['silence'] and(cohort is None or r['cohort']==cohort)and(rate is None or r['rate']==rate)]
            item={'cohort':cohort,'rate':rate,'cases':len(selected)}
            for window in ('raw','settled'):
                item[window]={'mean_rmse':float(np.mean([r[window]['rmse'] for r in selected])),
                    'max_abs_error':max(r[window]['max_abs_error'] for r in selected),
                    'passes_1e_6':sum(r[window]['passes_1e_minus6'] for r in selected)}
            result.append(item)
    return result


def strict_gate(candidate,baseline):
    details=[]
    for a,b in zip(candidate,baseline):
        assert (a['cohort'],a['rate'])==(b['cohort'],b['rate'])
        if a['cohort'] is None or a['rate'] is None:continue
        good=a['raw']['mean_rmse']<b['raw']['mean_rmse'] and a['settled']['mean_rmse']<b['settled']['mean_rmse'] and a['raw']['max_abs_error']<=b['raw']['max_abs_error']+1e-6
        details.append({'cohort':a['cohort'],'rate':a['rate'],'pass':good,'baseline':b,'candidate':a})
    return {'pass':all(r['pass'] for r in details),'checks':details}


def evaluate():
    lock=check();output=OUT/'RESULTS.json'
    if output.exists():raise FileExistsError(output)
    previous_pair=json.loads((ROOT/'hp-pair-own-wake/results.json').read_text())
    previous_ramp=json.loads((ROOT/'color-ramp-whole-path/results.json').read_text())
    expected_pair={api.key(r):r for r in previous_pair['rows']['hp_pair_own_public_gain']}
    expected_ramp={api.key(r):r for r in previous_ramp['rows']['paired_hp_colour_ramp']}
    sources={label:OUT/(label+'.cpp') for label in MODELS};records=api.records();all_rows={}
    with tempfile.TemporaryDirectory(prefix='color-zero-target-v6-') as temp:
        renderers=api.compile_models(sources,temp)
        for label,renderer in renderers.items():
            def one(r):
                sr,x=wavfile.read(r['input']);_,y=wavfile.read(r['reference'])
                z=api.render_audio(renderer,x,sr,r['block'],r['parameters'],r['events'])
                if not np.isfinite(z).all():raise RuntimeError('Nonfinite '+label+' '+str(api.key(r)))
                audio_hash=hashlib.sha256(z.tobytes()).hexdigest()
                if label=='baseline_hp_pair':assert audio_hash==expected_pair[api.key(r)]['audio_sha256']
                if label=='old_identity_ramp':assert audio_hash==expected_ramp[api.key(r)]['audio_sha256']
                return {**api.describe(r),'silence':not bool(np.any(x)),'raw':api.metrics(z,y),
                    'settled':api.metrics(z[round(.5*sr):],y[round(.5*sr):]),'audio_sha256':audio_hash}
            with ThreadPoolExecutor(max_workers=4) as pool:all_rows[label]=list(pool.map(one,records))
            print('Evaluated',label,len(records),'complete recordings',flush=True)
    summaries={label:summary(rows) for label,rows in all_rows.items()}
    legacy=summary(previous_pair['rows']['baseline']);regressions=[];containment=[]
    for label in ('old_identity_ramp','zero_gain_rbj_ramp'):
        for base_name,base_rows in [('hp_pair',all_rows['baseline_hp_pair']),('old_identity',all_rows['old_identity_ramp'])]:
            if label=='old_identity_ramp'and base_name=='old_identity':continue
            for old,new in zip(base_rows,all_rows[label]):
                assert api.key(old)==api.key(new)
                if label=='zero_gain_rbj_ramp'and base_name=='old_identity':containment.append({**api.describe(new),'audio_equal':old['audio_sha256']==new['audio_sha256']})
                if not new['silence'] and(new['raw']['rmse']>old['raw']['rmse']or new['raw']['max_abs_error']>old['raw']['max_abs_error']):
                    regressions.append({'model':label,'baseline':base_name,**api.describe(new),
                        'old':old['raw'],'new':new['raw'],'rms_increase':new['raw']['rmse']-old['raw']['rmse'],
                        'max_increase':new['raw']['max_abs_error']-old['raw']['max_abs_error']})
    gates={label:{'versus_hp_pair':strict_gate(summaries[label],summaries['baseline_hp_pair']),
        'versus_original_v025':strict_gate(summaries[label],legacy)} for label in ('old_identity_ramp','zero_gain_rbj_ramp')}
    check();dump(output,{'declaration_sha256':sha(OUT/'DECLARATION.json'),'selection_data_only':True,
        'baseline_hp_pair_and_old_ramp_match_all616_prior_audio_hashes':True,'all_outputs_finite':True,
        'summaries':summaries,'strict_gates':gates,'strict_regressions':regressions,'only_change_containment':containment,'rows':all_rows})
    with (OUT/'strict-regressions.csv').open('w') as f:
        fields=['model','baseline','cohort','run','rate','block','case','probe','old_rmse','new_rmse','rms_increase','old_max','new_max','max_increase'];writer=csv.DictWriter(f,fieldnames=fields);writer.writeheader()
        for r in regressions:writer.writerow({**{k:r[k] for k in fields[:8]},'old_rmse':r['old']['rmse'],'new_rmse':r['new']['rmse'],'rms_increase':r['rms_increase'],'old_max':r['old']['max_abs_error'],'new_max':r['new']['max_abs_error'],'max_increase':r['max_increase']})
    print(json.dumps({'overall':{label:summaries[label][0]for label in MODELS},'new_strict_gate':gates['zero_gain_rbj_ramp'],'changed_recordings_vs_old':sum(not r['audio_equal']for r in containment)},indent=2),flush=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('command',choices=('prepare','evaluate'));args=parser.parse_args()
    {'prepare':prepare,'evaluate':evaluate}[args.command]()


if __name__=='__main__':main()
