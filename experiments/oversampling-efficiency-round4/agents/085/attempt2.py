from pathlib import Path
import json,subprocess
out=Path(__file__).parent
cmd=json.load(open(out/'attempt1-build.json'))['argv'];cmd[1:1]=['-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1']
r=subprocess.run(cmd,capture_output=True,text=True);(out/'attempt2-build.json').write_text(json.dumps({'argv':cmd,'exit':r.returncode,'stdout':r.stdout,'stderr':r.stderr},indent=2));print(r.returncode,r.stderr[:2000])
if r.returncode==0:
 r=subprocess.run(['/private/tmp/fatstack-r4-085/probe'],capture_output=True,text=True);(out/'attempt2-run.json').write_text(json.dumps({'argv':['/private/tmp/fatstack-r4-085/probe'],'exit':r.returncode,'stdout':r.stdout,'stderr':r.stderr},indent=2));print(r.returncode,r.stdout,r.stderr)
 if r.returncode==0:(out/'attempt2-scalars.json').write_text(json.dumps(json.loads(r.stdout),indent=2))
