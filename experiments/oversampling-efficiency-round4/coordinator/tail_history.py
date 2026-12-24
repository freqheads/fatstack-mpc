"""Read-only Fatstack history instrumentation to localize retained8k tail failure."""
from pathlib import Path
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256,write_json
from dsp_lab.workspace import audio_workspace
import numpy as np
import sys,subprocess,shutil,json,datetime,hashlib
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent;BASE=Path('/private/tmp/fatstack-r3-post-balanced');STAGE=Path('/private/tmp/fatstack-r4-tail-history');assert not STAGE.exists();STAGE.mkdir();shutil.copytree(BASE/'src',STAGE/'src')
p=STAGE/'src/LimiterIsland.h';s=p.read_text();anchor='public:\n    void reserve';assert anchor in s
s=s.replace(anchor,'''public:
    void diagnosticHistory(double* v)const {
        const auto& f=history[(cursor-1)&127];const auto& d=history[(cursor-33)&127];
        v[0]=f.input[0];v[1]=f.input[1];v[2]=f.knee;v[3]=f.gain;v[4]=f.active;v[5]=f.post;
        v[6]=d.input[0];v[7]=d.input[1];v[8]=d.gain;v[9]=d.active;v[10]=d.post;
        v[11]=mode;v[12]=remaining;v[13]=interpolationBound;v[14]=safeFrames;v[15]=d.knee;
        v[16]=value(0,0,0,cursor-1);v[17]=value(0,1,0,cursor-1);
    }
    void reserve''');p.write_text(s)
p=STAGE/'src/Fatstack.cpp';s=p.read_text();anchor='    void copyIslandCounters(';idx=s.index(anchor);s=s[:idx]+'    void diagnosticHistory(double* v)const {island.diagnosticHistory(v);}\n'+s[idx:];s+='''
#ifdef FATSTACK_LIMITER_ISLAND
extern "C" __attribute__((visibility("default"))) void FatstackHistoryDiagnostic(AEffect* effect,double* values){
 auto* plugin=static_cast<FatstackSkin*>(mpc::detail::self(effect));if(plugin&&values)plugin->diagnosticHistory(values);
}
#endif
''';p.write_text(s)
# Preserve the exact existing regression host schedule. Instrument only after process.
parent=ROOT/'experiments/oversampling-fidelity-round3/agents/097/host.cpp';s=parent.read_text().replace('req(argc==9,','req(argc==10,')
s=s.replace('std::vector<float>x(2*n),y(2*n);','req(block==1,"Diagnostic requires callback1");std::vector<float>x(2*n),y(2*n);')
s=s.replace('const double seconds[]={','using Snapshot=void(*)(AEffect*,double*);auto snapshot=reinterpret_cast<Snapshot>(dlsym(l,"FatstackHistoryDiagnostic"));req(snapshot,"diagnostic export");std::ofstream dump(v[9],std::ios::binary);\n const double seconds[]={')
s=s.replace('e->processReplacing(e,in,out,count);','e->processReplacing(e,in,out,count);double values[18];snapshot(e,values);dump.write(reinterpret_cast<char*>(values),sizeof(values));')
(STAGE/'host.cpp').write_text(s);(HERE/'tail-history-host.cpp').write_text(s)
for name in ['LimiterIsland.h','Fatstack.cpp']:
 r=subprocess.run(['diff','-u','--label','a/src/'+name,'--label','b/src/'+name,str(BASE/'src'/name),str(STAGE/'src'/name)],capture_output=True,text=True)
 with (HERE/'tail-history.patch').open('a')as f:f.write(r.stdout)
x=np.load('/private/tmp/fatstack-r3-076/8000-color_controls.npy')
plan={'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'objective':'Localize064 tail mismatch by reading existing history after callback1; require diagnostic outputs exact to001 before interpreting snapshots. Reused regression, no fresh holdout.','fields':['inputL','inputR','knee','gain','active','post','delayedInputL','delayedInputR','delayedGain','delayedActive','delayedPost','mode','remaining','bound','safeFrames','delayedKnee','nativeValueL','nativeValueR'],'source_hashes':{p.name:sha256(p)for p in [STAGE/'src/Fatstack.cpp',STAGE/'src/LimiterIsland.h',STAGE/'host.cpp',Path(__file__)]},'input_sha256':hashlib.sha256(x.tobytes()).hexdigest(),'rate':8000,'callback':1,'events':True,'policy':'contraction-off, existing vendor objects','routes':['adaptive1x','adaptive8x','fixed8x'],'windows':[[1000,9000],[9000,11080],[11080,11592],[11592,12000]],'limits':['Source instrumentation can alter compiler context: no interpretation if output changes.','Native route value uses actual unchanged value() expression, not Frame.legacy placeholders.','Snapshots/outputs temporary and discarded after scalar analysis.','No CPU/fidelity/ARM claim.']};write_json(HERE/'tail-history-plan.json',plan)
result={'status':'running','plan_sha256':sha256(HERE/'tail-history-plan.json'),'commands':[],'qualification':[],'comparisons':[],'windows':[]}
def build(cmd):
 p=subprocess.run(cmd,capture_output=True,text=True);result['commands'].append({'argv':cmd,'exit':p.returncode,'stderr':p.stderr});write_json(HERE/'results/tail-history.json',result);assert p.returncode==0,p.stderr
try:
 old=json.loads((ROOT/'experiments/oversampling-fidelity-round3/coordinator/results/post-gain.json').read_text())
 for variant in ['adaptive','fixed']:
  cmd=next(c for c in old['commands']if '-dynamiclib'in c and c[-1]==str(BASE/(variant+'.dylib')));cmd=[v.replace(str(BASE/'src'),str(STAGE/'src'))for v in cmd];cmd[cmd.index('-o')+1]=str(STAGE/(variant+'.dylib'));build(cmd)
 flags=['-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I/Users/cnolet/Documents/New project 2/FATSTACK-build/mpc-plugin-builder-sdk/framework','-I'+str(get_include())]
 build(['clang++',*flags,str(STAGE/'host.cpp'),'-o',str(STAGE/'host')])
 from dsp_lab.hosts import render_float32
 captures={};snapshots={}
 with audio_workspace()as work:
  for name,variant,factor in [('adaptive1x','adaptive',0),('adaptive8x','adaptive',3),('fixed8x','fixed',3)]:
   common=['8000','1',str(factor),'1',str(len(x)),str(work/'trace.json'),'0']
   baseline=render_float32(['/private/tmp/fatstack-r3-097/host',str(Path('/private/tmp/fatstack-r4-001/off')/(variant+'.dylib')),*common],x)
   y=render_float32([str(STAGE/'host'),str(STAGE/(variant+'.dylib')),*common,str(work/'snapshot.f64')],x)
   unequal=int(np.count_nonzero(y.view(np.uint32)!=baseline.view(np.uint32)));result['qualification'].append({'route':name,'unequal_words':unequal,'output_sha256':hashlib.sha256(y.tobytes()).hexdigest()});assert unequal==0,'Instrumentation changed output; stop interpretation.'
   captures[name]=y;snapshots[name]=np.fromfile(work/'snapshot.f64',dtype=np.float64).reshape(-1,18);assert len(snapshots[name])==len(x)
  for a,b in [('adaptive8x','fixed8x'),('adaptive8x','adaptive1x')]:
   for columns,label in [([0,1,2,3,4,5,6,7,8,9,10,15],'signal/knee/gain/activity'),([16,17],'nativeValue')]:
    left=snapshots[a][:,columns];right=snapshots[b][:,columns];different=np.any(left.view(np.uint64)!=right.view(np.uint64),axis=1);indices=np.flatnonzero(different);result['comparisons'].append({'a':a,'b':b,'fields':label,'unequal_rows':int(len(indices)),'first_unequal_frame':int(indices[0])if len(indices)else None,'maximum_absolute_difference':float(np.max(np.abs(left-right)))})
  for lo,hi in plan['windows']:
   for name in captures:
    s=snapshots[name][lo:hi];y=captures[name][lo:hi];row={'route':name,'start':lo,'end':hi,'input_peak':float(np.max(np.abs(s[:,:2]))),'input_rms':float(np.sqrt(np.mean(s[:,:2]**2))),'input_mean':s[:,:2].mean(axis=0).tolist(),'output_peak':float(np.max(np.abs(y))),'output_rms':float(np.sqrt(np.mean(y.astype(float)**2))),'knee_range':[float(s[:,2].min()),float(s[:,2].max())],'gain_range':[float(s[:,3].min()),float(s[:,3].max())],'active_frames':int(np.count_nonzero(s[:,4])),'post_frames':int(np.count_nonzero(s[:,5])),'modes':np.unique(s[:,11]).astype(int).tolist(),'native_value_rms':float(np.sqrt(np.mean(s[:,16:18]**2))),'input_second_diff_peak':float(np.max(np.abs(np.diff(s[:,:2],n=2,axis=0))))}
    row['dominant_input_hz']=[]
    for c in range(2):
     bins=np.abs(np.fft.rfft(s[:,c]));indices=np.argsort(bins)[-3:][::-1];row['dominant_input_hz'].append([float(i*8000/len(s))for i in indices])
    result['windows'].append(row)
  result['transition_samples']={name:[{'sample':int(i),'mode':int(s[i,11]),'remaining':int(s[i,12]),'safeFrames':int(s[i,14])}for i in np.flatnonzero(np.diff(s[:,11],prepend=s[0,11]))]for name,s in snapshots.items()}
 result['status']='complete'
except Exception as e:result['status']='failed';result['error']=str(e);raise
finally:write_json(HERE/'results/tail-history.json',result)
print(result['comparisons'],flush=True)
print([r for r in result['windows']if r['start']==11592],flush=True)
