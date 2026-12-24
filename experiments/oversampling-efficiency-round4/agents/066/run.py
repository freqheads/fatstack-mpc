import json, shutil, subprocess
from pathlib import Path
from dsp_lab.provenance import sha256, write_json
HERE=Path(__file__).resolve().parent
STAGE=Path('/private/tmp/fatstack-r4-066')
SDK=Path('/Users/cnolet/Documents/New project 2/FATSTACK-build/mpc-plugin-builder-sdk/framework')
sources={'released_baseline':Path('/private/tmp/fatstack-1.3.0/Fatstack/build/native/fatstack.dylib'),'corrected_default':Path('/private/tmp/fatstack-r3-post-balanced/default.dylib'),'private_candidate':Path('/private/tmp/fatstack-r3-post-balanced/adaptive.dylib')}
commands=[]
cmd=['clang++','-std=c++17','-O1','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-ffp-contract=off','-fno-fast-math','-I'+str(SDK),str(HERE/'audit.cpp'),'-o',str(STAGE/'audit')]
commands.append(cmd);subprocess.run(cmd,check=True,capture_output=True)
ids=['output','fatness','color','gain','oversampling','auto_gain','mix','meter_in_l','meter_in_r','meter_out_l','meter_out_r','clip_in_l','clip_in_r','clip_out_l','clip_out_r','ui_oversampling_menu','ui_mix_popup']
names=['Output','Fatness','Color','Gain','Oversampling','Auto Gain','Mix','In L','In R','Out L','Out R','Clip In L','Clip In R','Clip Out L','Clip Out R','Oversampling Menu','Mix Popup']
defaults=[2/3,0,0,.5,0,0,1,0,0,0,0,0,0,0,0,0,0]
rows={};failures=[];hashes={}
for name,path in sources.items():
 target=STAGE/(name+'.dylib');shutil.copy2(path,target);hashes[str(path)]=sha256(path)
 cmd=[str(STAGE/'audit'),str(target)];commands.append(cmd)
 r=subprocess.run(cmd,capture_output=True,text=True);r.check_returncode();row=json.loads(r.stdout);rows[name]=row
 checks={'count':row['count']==17,'latency':row['latency']==32,'ids':[p['id'] for p in row['parameters']]==ids,'names':[p['name'] for p in row['parameters']]==names,'defaults':all(abs(p['default_normalized']-d)<1e-6 for p,d in zip(row['parameters'],defaults)),'all_normalized_readbacks':all(s['requested']==s['readback'] for p in row['parameters'] for s in p['samples'])}
 out=row['parameters'][0];gain=row['parameters'][3];over=row['parameters'][4]
 checks.update(output_range=out['min']==-24 and out['max']==12,output_neutral=abs(out['samples'][3]['physical'])<2e-6,gain_range=gain['min']==-36 and gain['max']==36,gain_center=gain['samples'][2]['physical']==0,oversampling_index=over['id']=='oversampling' and over['index']==4,oversampling_choices=[s['physical'] for s in over['samples']]==[0,1,2,2,2,3])
 row['checks']=checks;failures.extend(name+':'+k for k,v in checks.items() if not v)
negative_ids=ids.copy();negative_ids[0],negative_ids[3]=negative_ids[3],negative_ids[0]
negative={'swapped_output_gain_ids_rejected':negative_ids!=[p['id'] for p in rows['private_candidate']['parameters']],'incorrect_output_center_half_rejected':abs(rows['private_candidate']['parameters'][0]['samples'][2]['physical'])>1,'incorrect_output_range_gain_range_rejected':rows['private_candidate']['parameters'][0]['min']!=-36}
hashes.update({str(HERE/'audit.cpp'):sha256(HERE/'audit.cpp'),str(HERE/'run.py'):sha256(HERE/'run.py'),str(SDK/'mpc_plugin.h'):sha256(SDK/'mpc_plugin.h'),str(STAGE/'audit'):sha256(STAGE/'audit')})
write_json(HERE/'result.json',{'worker':'066','status':'pass' if not failures and all(negative.values()) else 'fail','question':'All 17 parameter IDs/order/names/defaults and normalized readback on actual native wrapper artifacts','commands':commands,'hashes':hashes,'rows':rows,'negative_controls':negative,'execution_incidents':[{'phase':'initial host compile','exit':1,'error':"fatal error: cstdint file not found",'resolution':'Added explicit SDK C++ standard-header include path from prior campaign recipe; no test expectations changed.'}],'failures':failures,'limits':['Actual native dynamic libraries loaded through VSTPluginMain and SDK access API; SDK object layout assumed identical to baseline build.','No audio processed, clocks, CPU benchmarks, hardware, state restore or complete fidelity claims.','Corrected CMSIS candidate and released baseline binaries pre-existed; copied without mutation. No new DSP implementation.','Host effGetParamName truncates long names; complete names and IDs inspected through SDK param metadata.','Gain SDK physical decoding audited here; audio DSP explicit FMA gainPlain numerical behavior is outside this control-only audit.']})
print(json.dumps({'status':'pass' if not failures else 'fail','failures':failures,'negative_controls':negative}))
