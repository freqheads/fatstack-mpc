from pathlib import Path
import json,subprocess
out=Path(__file__).parent;stage=Path('/private/tmp/fatstack-r4-085')
s=(out/'attempt1-probe.cpp').read_text();pos=s.index('std::printf(')
s=s[:pos]+'''FatstackLimiterIsland q;q.prepare(64,48000);q.reset(3);
auto quiet=q.observeFrame(0,0,.9f);assert(quiet.linear&&quiet.request==6);
auto hot=q.observeFrame(2,-2,.9f);assert(!hot.linear&&hot.request==3);
q.reset(3);int variationRejected=0;for(int n=0;n<100;++n){auto o=q.observeFrame(n%2?.01:-.01,n%2?-.01:.01,.9f);if(!o.linear){assert(o.request==3);++variationRejected;}}assert(variationRejected>0);
q.reset(3);auto invalid=q.observeFrame(INFINITY,0,.9f);assert(!invalid.linear&&invalid.request==3);
std::printf("{\\\"quiet_native_request\\\":%d,\\\"hot_fir_request\\\":%d,\\\"subknee_variation_rejections\\\":%d,\\\"nonfinite_fir_request\\\":%d}\\n",quiet.request,hot.request,variationRejected,invalid.request);
''' +s[pos:]
(out/'attempt3-probe.cpp').write_text(s);(stage/'probe3.cpp').write_text(s)
cmd=json.load(open(out/'attempt2-build.json'))['argv'];cmd[cmd.index(str(stage/'probe.cpp'))]=str(stage/'probe3.cpp');cmd[-1]=str(stage/'probe3')
r=subprocess.run(cmd,capture_output=True,text=True);(out/'attempt3-build.json').write_text(json.dumps({'argv':cmd,'exit':r.returncode,'stdout':r.stdout,'stderr':r.stderr},indent=2));print(r.returncode,r.stderr[:1000])
if r.returncode==0:
 r=subprocess.run([str(stage/'probe3')],capture_output=True,text=True);(out/'attempt3-run.json').write_text(json.dumps({'argv':[str(stage/'probe3')],'exit':r.returncode,'stdout':r.stdout,'stderr':r.stderr},indent=2));print(r.returncode,r.stdout,r.stderr)
 if r.returncode==0:(out/'attempt3-scalars.json').write_text(json.dumps([json.loads(l) for l in r.stdout.splitlines()],indent=2))
