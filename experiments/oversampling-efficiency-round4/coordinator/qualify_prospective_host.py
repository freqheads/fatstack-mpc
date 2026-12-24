"""Qualify exact Fatstack event semantics before any fresh-input candidate capture."""
from pathlib import Path
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256,write_json
from dsp_lab import signals
import sys,json,datetime,hashlib,subprocess
import numpy as np
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent;OUT=Path('/private/tmp/fatstack-r4-prospective-host-final');assert not OUT.exists();OUT.mkdir()
SDK=Path('/Users/cnolet/Documents/New project 2/FATSTACK-build/mpc-plugin-builder-sdk/framework');plugin=Path('/private/tmp/fatstack-r4-001/off/adaptive.dylib');historical=Path('/private/tmp/fatstack-stable-island-final/host')
plan={'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'partition':'Union of original nominal callback boundaries and event samples; split callback without resetting the nominal block grid. Independently constructed as sorted boundary union, cross-checked with062.', 'sdk_readback':'Real MPC-SDK plugin instances expose stored sampleRate/maxBlockSize through pinned public SDK accessors. Read/require them. Control-echo double is not an SDK instance and uses explicit test-only flag to skip that inspection. Inner-Core effective clocks remain outside this readback.', 'objective':'Verify initial/readback controls, exact before-sample Color events, factor mapping, callback partition and latency through a Fatstack17-ID control-echo double; reject wrong readback; actual-plugin no-event raw parity on reused regression input. No fresh cohort candidate output.','source_hashes':{p.name:sha256(p)for p in [HERE/'prospective_host.cpp',HERE/'prospective_control_double.cpp',ROOT/'experiments/adaptive-oversampling/host.cpp',Path(__file__)]},'host_build_include':str(get_include()),'events':[[0,0],[37,100],[1023,0],[8191,100],[14349,60]],'frames':16397,'callbacks':[1,37,128,511],'factors':[1,2,4,8],'fake_modes':[False,True],'actual_parity':{'rates':[8000,44100,48000,96000],'callbacks':[37,511],'factors':[1,2,4,8],'input':'Original busy_transients first16397frames; known regression, not fresh holdout.','controls':[65,60,0],'source_sha256':sha256(plugin),'historical_sha256':sha256(historical)},'acceptance':'All fake output words must match independent exact piecewise control arrays and callback statistics; wrong reference must be sensitive; wrong readback must fail; all actual no-event words exact. No CPU or sound-quality claim.'};write_json(HERE/'prospective-host-plan.json',plan)
result={'status':'running','plan_sha256':sha256(HERE/'prospective-host-plan.json'),'commands':[],'fake_cases':[],'actual_cases':[]}
def run(cmd,**kw):
 p=subprocess.run(cmd,capture_output=True,**kw)
 return p

def compile(cmd):
 p=run(cmd);result['commands'].append({'argv':cmd,'exit':p.returncode,'stdout':p.stdout.decode(errors='replace'),'stderr':p.stderr.decode(errors='replace')});write_json(HERE/'results/prospective-host.json',result);assert p.returncode==0,p.stderr
flags=['-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(SDK),'-I'+str(get_include())]
try:
 compile(['clang++',*flags,str(HERE/'prospective_host.cpp'),'-o',str(OUT/'host')])
 for name,extra in [('echo',[]),('wrong',['-DFATSTACK_DOUBLE_WRONG_READBACK=1'])]:compile(['clang++',*flags,*extra,'-shared','-dynamiclib',str(HERE/'prospective_control_double.cpp'),'-o',str(OUT/(name+'.dylib'))])
 x=signals.stereo(signals.tone(signals.time_axis(48000,16397),113,0))
 def capture(binary,data,rate,block,factor,events):
  p=run([str(OUT/'host'),str(binary),str(rate),str(block),str(factor),str(int(events)),str(len(data)),str(OUT/'trace.json'),*(['control-double']if binary.name in ['echo.dylib','wrong.dylib']else[])],input=data.tobytes());assert p.returncode==0,p.stderr;assert len(p.stdout)==data.nbytes
  return np.frombuffer(p.stdout,dtype=np.float32).reshape(-1,2),json.loads((OUT/'trace.json').read_text())
 for events in plan['fake_modes']:
  for block in plan['callbacks']:
   for factor in plan['factors']:
    y,trace=capture(OUT/'echo.dylib',x,48000,block,factor,events)
    expected=np.empty_like(x);expected[:,0]=np.float32(.6);expected[:,1]=np.float32(int(np.log2(factor)))/np.float32(3)
    if events:
     for sample,color in plan['events']:expected[sample:,0]=np.float32(color)/np.float32(100)
    assert np.array_equal(y.view(np.uint32),expected.view(np.uint32))
    boundaries=set(range(0,len(x),block))|{len(x)}
    if events:boundaries.update(s for s,c in plan['events']if s<len(x))
    ordered=sorted(boundaries);counts=[b-a for a,b in zip(ordered[:-1],ordered[1:])]
    assert trace['frames']==len(x)and trace['callbacks']==len(counts)and trace['minimum_callback']==min(counts)and trace['maximum_callback']==max(counts)
    if events:
     expected_count={1:16397,37:447,128:133,511:37}[block];assert len(counts)==expected_count
    assert [e['sample']for e in trace['events']]==([s for s,c in plan['events']]if events else[])
    wrong=expected.copy()
    if events:wrong[37,0]=0
    else:wrong[:,0]=0
    sensitive=int(np.count_nonzero(y.view(np.uint32)!=wrong.view(np.uint32)));assert sensitive>0
    result['fake_cases'].append({'events':events,'block':block,'factor':factor,'exact':True,'wrong_expected_unequal_words':sensitive,'output_sha256':hashlib.sha256(y.tobytes()).hexdigest(),'trace':trace})
 p=run([str(OUT/'host'),str(OUT/'wrong.dylib'),'48000','37','8','1',str(len(x)),str(OUT/'wrong-trace.json'),'control-double'],input=x.tobytes());assert p.returncode!=0 and b'readback'in p.stderr
 result['wrong_readback']={'exit':p.returncode,'stderr':p.stderr.decode(errors='replace'),'stdout_bytes':len(p.stdout)}
 sys.path.insert(0,str(ROOT/'experiments/adaptive-ceiling-swarm/agents/002'));import benchmark as recipe
 from types import SimpleNamespace
 for rate in plan['actual_parity']['rates']:
  data,_=recipe.workload('busy_transients',rate);data=data[:16397]
  for block in plan['actual_parity']['callbacks']:
   for factor in plan['actual_parity']['factors']:
    y,trace=capture(plugin,data,rate,block,factor,False)
    assert trace['sdk_stored_rate']==rate and trace['sdk_max_block']==block
    old,_=recipe.study.render(SimpleNamespace(output=historical.parent,plugin=plugin),data,rate,block,[65,60,0],str(factor)+'x',False)
    unequal=int(np.count_nonzero(y.view(np.uint32)!=old.view(np.uint32)));assert unequal==0
    result['actual_cases'].append({'rate':rate,'block':block,'factor':factor,'unequal_words':unequal,'input_sha256':hashlib.sha256(data.tobytes()).hexdigest(),'output_sha256':hashlib.sha256(y.tobytes()).hexdigest(),'trace':trace})
 result['status']='complete';result['host_sha256']=sha256(OUT/'host');result['summary']={'fake_exact':len(result['fake_cases']),'actual_parity_exact':len(result['actual_cases']),'wrong_readback_rejected':True}
except Exception as e:result['status']='failed';result['error']=str(e);raise
finally:write_json(HERE/'results/prospective-host.json',result)
print(result.get('summary'),flush=True)
