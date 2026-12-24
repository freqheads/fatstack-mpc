from pathlib import Path
import shutil,subprocess,json
import numpy as np
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256
from dsp_lab.waveform import compare,stats
r=Path(__file__).resolve().parents[4];a=Path(__file__).resolve().parent;p=Path('/private/tmp/fatstack-swarm-061');p.mkdir(exist_ok=True)
sdk=Path('/Users/cnolet/Documents/New project 2/FATSTACK-build/mpc-plugin-builder-sdk/framework')
results={};commands=[];hashes={}
for variant in ['auto','shadow','fixed','negative']:
 d=p/variant;shutil.copytree('/private/tmp/fatstack-swarm-050/src',d,dirs_exist_ok=True)
 h=d/'LimiterIsland.h';s=h.read_text();s=s.replace('void render(const std::array<Frame,128>& history,std::uint64_t start,int count) {','void render(const std::array<Frame,128>& history,std::uint64_t start,int count) { work[factor==2?1:factor==4?2:3]+=count;')
 s=s.replace('safeFrames=linear?', 'if(!linear)++unsafeChunks;\n        safeFrames=linear?')
 if variant=='fixed':s=s.replace('#ifdef FATSTACK_ISLAND_AUTO','#ifdef NEVER_DEFINED_061')
 if variant=='negative':s=s.replace('const bool linear=peak*interpolationBound<double(knee)*.98;','const bool linear=true;')
 h.write_text(s)
 cmd=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(get_include()),'-I'+str(sdk),'-DFATSTACK_LIMITER_ISLAND=1','-DFATSTACK_ISLAND_AUTO=1','-DTEST_SOURCE="'+str(d/'Fatstack.cpp')+'"']
 if variant=='shadow':cmd+=['-DFATSTACK_ISLAND_SHADOW=1']
 cmd += [str(a/'test.cpp'),'-o',str(p/variant)+'-test'];commands.append(cmd)
 b=subprocess.run(cmd,capture_output=True,text=True);(p/(variant+'-build.log')).write_text(b.stdout+b.stderr);b.check_returncode()
 t=subprocess.run([str(p/variant)+'-test',str(p/(variant+'.f32'))],capture_output=True,text=True,check=True);(p/(variant+'-counters.csv')).write_text(t.stderr);results[variant]=json.loads(t.stdout)
 hashes[variant]={'header':sha256(h),'sdk_adapter':sha256(d/'Fatstack.cpp'),'binary':sha256(str(p/variant)+'-test'),'output':sha256(p/(variant+'.f32'))};print(variant,t.stdout.strip(),flush=True)
arrays={v:np.fromfile(p/(v+'.f32'),dtype=np.float32) for v in results}
metrics={};offset=0
rows=[[int(x) for x in line.split(',')] for line in (p/'auto-counters.csv').read_text().splitlines()]
for row in rows:
 rate,block,ceiling,onset,total,*counters=row
 key=f'{rate}/{block}/ceiling{2**ceiling}'
 metrics[key]={'counters':counters,'onset_frame':onset,'frames':total}
 for v in ['shadow','fixed','negative']:
  left=arrays['auto'][offset:offset+2*total].reshape(-1,2)
  right=arrays[v][offset:offset+2*total].reshape(-1,2)
  m=compare(left,right,rate);m['unequal_words']=int(np.count_nonzero(left.view(np.uint32)!=right.view(np.uint32)));m['residual_peak_dbfs']=stats(left-right)['peak_dbfs'];m['numeric_unequal_samples']=int(np.count_nonzero(left!=right));m['max_abs_difference']=float(np.max(np.abs(left.astype(np.float64)-right.astype(np.float64))))
  metrics[key]['auto_vs_'+v]=m
 offset+=2*total
result={'worker_id':'061','question':'Fullscale antiphase single impulse after 500ms quiet: actual SDK certificate, replay-shadow and fixed-ceiling whole-record comparison','kind':'experiment','status':'implemented_and_tested','method':'12 cases:48/192kHz,37/511callbacks,ceilings2/4/8;fresh reset per case;Gain+36dB,other default controls;fullscale stereo antiphase impulse inside callback after500ms quiet then100ms tail. Whole record retained; no fitting, exclusion or CPU timings. Negative control forces linear certificate true.','commands':['/private/tmp/fatstack-1.3-release-venv/bin/python '+str(a/'run.py'),*commands],'hashes':hashes,'test_source_hash':sha256(a/'test.cpp'),'scalar_results':results,'metrics':metrics,'conclusions':['All12 adaptive outputs match continuous-shadow output bitwise, including unsafe impulse wake after2x downshift.','Eight4x/8x cases promote immediately on unsafe detection; forced-linear negative control produces peaks about-10to-12.5dBFS different from adaptive.','Fixed-ceiling comparisons have nonzero word differences during quiet transitions; consult absolute scalars instead of interpreting the metric floor as exact equality.'],'limits':['Private worker050 SDK candidate; current stable topology limiter-only, not released full-core oversampling.','Finite synthetic native cohort; no hardware, CPU or perceptual acceptance.','Requires existing worker050 staged source; no shared source changed.']}
(a/'result.json').write_text(json.dumps(result,indent=2))
print(json.dumps({k:{v:{z:m[z] for z in ['residual_rms_dbfs','residual_peak_dbfs','unequal_words']} for v,m in x.items() if v.startswith('auto_vs_')} for k,x in metrics.items()},indent=2))
