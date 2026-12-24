from pathlib import Path
import json,subprocess,numpy as np
from dsp_lab.provenance import sha256
A=Path(__file__).resolve().parent;P=Path('/private/tmp/fatstack-r2-027');r=json.loads((A/'result.json').read_text())
cmd=r['commands'][0];test=cmd[:cmd.index('-shared')]+['-fsanitize=address,undefined','-fno-omit-frame-pointer',str(A/'contracts.cpp'),'-o',str(P/'contracts-asan')]
subprocess.run(test,check=True,capture_output=True);subprocess.run([str(P/'contracts-asan')],check=True)
def taps(s,f):
 n=np.arange(s*f+1);t=n-(s*f)/2;c=.46/f;h=2*c*np.sinc(2*c*t)*(.42-.5*np.cos(2*np.pi*n/(s*f))+.08*np.cos(4*np.pi*n/(s*f)));return h/h.sum()
a=[]
for f in [2,4,8]:
 for hz in [1000,10000,20000,21000,22500]:
  w=2*np.pi*hz/(48000*f)
  def gain(up,down):
   u=taps(up,f);d=taps(down,f);return float(20*np.log10(abs(np.dot(u,np.exp(-1j*w*np.arange(len(u))))*np.dot(d,np.exp(-1j*w*np.arange(len(d)))))))
  a.append({'factor':f,'hz':hz,'candidate_analytic_gain_db':gain(16,48),'old_analytic_gain_db':gain(32,32)})
r['scalar_results']['analytic_linear_frequency_response']=a
r['scalar_results']['sanitized_contracts']='Three native factors: complete block32 versus singleframe double output memcmp exact; impulse peak64+32=96; allfinite. ASAN+UBSAN passes.'
r['commands'] += [test,[str(P/'contracts-asan')]]
r['hashes'].update({'contracts':sha256(A/'contracts.cpp'),'contracts_binary':sha256(P/'contracts-asan'),'qualify_recipe':sha256(A/'qualify.py'),'recipe':sha256(A/'run.py')})
r['conclusion']='0/18 old samefactor preservation screens. At8x versus003longref, clipped20k RMS improves3.46dB and two-tone21.00dB overraw1x, BUTlinear20kfidelity worsens34.46dB andtransients3.14dB. Actual20k gain≈−2.348dB versusold−1.166dB. Unequal16+48 allocation fails balancedfidelity objective; no promotion or cost claim.'
(A/'result.json').write_text(json.dumps(r,indent=2)+'\n')
print(r['conclusion'])
