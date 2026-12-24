"""Fatstack-only gate proxy bound; deferred legacy waveform remains reconstructed."""
import difflib
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys
from types import SimpleNamespace

from dsp_lab.provenance import sha256, write_json

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
BASE=Path('/private/tmp/fatstack-r2-059')
OUT=Path('/private/tmp/fatstack-r2-bounded-proxy')
report=HERE/'results/bounded-proxy-quality.json'
if report.exists():raise SystemExit('Preserve prior report; reconstruct in a fresh copy for another run')
write_json(report,{'status':'running','cases':[]})
try:
    shutil.copytree(BASE/'src',OUT/'src',dirs_exist_ok=True)
    core=OUT/'src/FatstackCore.h';old=core.read_text()
    needle='limiterObserver && std::abs(a[ch][n])>IdleGate::threshold*2 ? a[ch][n] :'
    assert old.count(needle)==1
    new=old.replace(needle,'limiterObserver && std::abs(a[ch][n])>IdleGate::threshold*2 ? std::copysign(1.0,a[ch][n]) :')
    core.write_text(new)
    (HERE/'bounded-proxy.patch').write_text(''.join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),
        fromfile='a/worker059/FatstackCore.h',tofile='b/bounded-proxy/FatstackCore.h')))
    parent=json.loads((HERE.parent/'agents/059/result.json').read_text());commands=[];tests=[]
    for original in parent['commands']:
        if not isinstance(original,list):continue
        command=[]
        for value in original:
            if value.endswith('.cpp'):
                source=Path(value);target=OUT/source.name
                target.write_text(source.read_text().replace(str(BASE)+'/',str(OUT)+'/'))
                # Wrapper source is staged already and must preserve its sibling includes.
                value=str(OUT/'src/Fatstack.cpp') if source.name=='Fatstack.cpp' else str(target)
            else:value=value.replace(str(BASE)+'/',str(OUT)+'/')
            command.append(value)
        commands.append(command)
        subprocess.run(command,check=True,capture_output=True)
        if '-dynamiclib' not in command:
            executable=Path(command[command.index('-o')+1]);run=subprocess.run([str(executable)],check=True,capture_output=True,text=True)
            tests.append({'executable':str(executable),'stdout':run.stdout,'stderr':run.stderr})
    sys.path.insert(0,str(ROOT/'experiments/adaptive-oversampling'));import run_study as study
    spec=importlib.util.spec_from_file_location('recipe002',ROOT/'experiments/adaptive-ceiling-swarm/agents/002/benchmark.py')
    recipe=importlib.util.module_from_spec(spec);spec.loader.exec_module(recipe)
    rows=[]
    for workload in ('quiet_bass','busy_transients','quiet_to_hot','silence_wake'):
        x,controls=recipe.workload(workload,48000)
        for factor in ('1x','2x','4x','8x'):
            args=SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=BASE/'auto.dylib')
            ref,_=study.render(args,x,48000,37,controls,factor,True)
            args.plugin=OUT/'auto.dylib';y,trace=study.render(args,x,48000,37,controls,factor,True)
            rows.append({'workload':workload,'factor':factor,'events':True,'block':37,
                         'metrics':study.score(ref,y,48000),'trace':trace})
    assert all(r['metrics']['unequal_float_words']==0 for r in rows)
    write_json(report,{'status':'complete','candidate':str(OUT/'auto.dylib'),'parent':str(BASE/'auto.dylib'),
        'method':'For observer-only deferred core values already larger than two gate thresholds, use signed1 hotness proxy; tiny values still use actual clip. Legacy graph unchanged.',
        'reason':'Actual knee .9..1 is far above gate threshold; post attenuation cannot make signed1 quiet. Proxy avoids introducing huge downstream Float intermediates; true legacy waveform reconstructed from retained input/knee/active/post/gain.',
        'commands':commands,'sdk_and_mix_tests':tests,'cases':rows,
        'hashes':{'source':sha256(core),'binary':sha256(OUT/'auto.dylib'),'recipe':sha256(Path(__file__))},
        'limits':['Native audio-value equivalence only; no CPU or MPC/listening claim.',
                  'Skipping original computations can change floating-point exception status flags; no fenv/trap equivalence claim.',
                  'Relies on Fatstack knee/gate ordering and actual default gate policy, not a generic clipping replacement.']})
    print('Bounded proxy:16 dynamic records exact; SDK and AutoGain/Mix/meter tests pass')
except Exception as exc:
    stderr=getattr(exc,'stderr',None)
    if isinstance(stderr,bytes):stderr=stderr.decode(errors='replace')
    write_json(report,{'status':'failed','error':str(exc),'stderr':stderr})
    raise
