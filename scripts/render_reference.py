#!/usr/bin/env python3
"""Offline reference rendering using a locally installed licensed VST3 or AU."""
import argparse, itertools, json, hashlib
from pathlib import Path
from dsp_lab.provenance import toolchain
import numpy as np
from scipy.io import wavfile
from dsp_lab.hosts import load_plugin
from compare import read, SR

def main():
    p=argparse.ArgumentParser()
    p.add_argument("plugin",help="Path to VST3 or macOS Audio Unit bundle")
    p.add_argument("--plugin-name",help="Plugin name for multi-plugin bundles")
    p.add_argument("--list",action="store_true")
    p.add_argument("--inputs",type=Path,default=Path("measurements/input"))
    p.add_argument("--out",type=Path,default=Path("measurements/reference"))
    p.add_argument("--fatness",nargs="+",type=float,default=[0,25,50,75,100])
    p.add_argument("--color",nargs="+",type=float,default=[0,25,50,75,100])
    p.add_argument("--gain",nargs="+",type=float,default=[-12,0,12])
    p.add_argument("--fatness-param",default="fatness")
    p.add_argument("--color-param",default="color")
    p.add_argument("--gain-param",default="gain")
    p.add_argument("--percent-scale",type=float,choices=[1,100],default=100,
                   help="100 for parameters expressed as percent; 1 for fractions")
    p.add_argument("--confirm-gain-db",action="store_true",help="Confirm discovered gain parameter uses dB")
    p.add_argument("--overwrite",action="store_true")
    a=p.parse_args()
    def host():
        kw={"plugin_name":a.plugin_name} if a.plugin_name else {}
        return load_plugin(a.plugin,**kw)
    fx=host()
    if a.list:
        for name,param in fx.parameters.items():
            print(name,repr(param), "current:",getattr(fx,name))
        return
    if not a.confirm_gain_db: p.error("Inspect --list first, then confirm gain units with --confirm-gain-db")
    names=[a.fatness_param,a.color_param,a.gain_param]
    if len(set(names))!=3 or any(n not in fx.parameters for n in names):
        p.error("Parameter mapping invalid; use --list and override parameter names")
    if any(not 0<=v<=100 for v in a.fatness+a.color): p.error("Fatness and Color must be percentages 0..100")
    inputs=sorted(a.inputs.glob("*.wav"))
    if not inputs: p.error("No input WAVs; run compare.py generate first")
    for f,c,g in itertools.product(a.fatness,a.color,a.gain):
        folder=a.out/f"F{f:g}_C{c:g}_G{g:g}"
        folder.mkdir(parents=True,exist_ok=True)
        values=[f*a.percent_scale/100,c*a.percent_scale/100,g]
        records=[]
        for path in inputs:
            dest=folder/path.name
            if dest.exists() and not a.overwrite: raise FileExistsError(f"{dest}: use --overwrite or a fresh output directory")
            # New instance for each probe to avoid state carry-over.
            fx=host()
            for name,value in zip(names,values):
                setattr(fx,name,value)
                actual=float(getattr(fx,name))
                if not np.isclose(actual,value,atol=.11,rtol=0):
                    raise ValueError(f"{name}: requested {value}, read back {actual}")
            x=read(path).T.astype(np.float32)
            y=np.asarray(fx.process(x,SR,buffer_size=128,reset=True))
            if y.shape!=x.shape or not np.isfinite(y).all():
                raise ValueError(f"Unexpected output for {path}: {y.shape}")
            tmp=dest.with_suffix(".tmp.wav")
            wavfile.write(tmp,SR,y.T.astype(np.float32)); tmp.replace(dest)
            records.append({"file":path.name,"input_sha256":hashlib.sha256(path.read_bytes()).hexdigest(),"output_sha256":hashlib.sha256(dest.read_bytes()).hexdigest()})
        (folder/"manifest.json").write_text(json.dumps({"plugin":a.plugin, 'dsp_lab': toolchain(),"plugin_name":a.plugin_name,"sample_rate":SR,"buffer_size":128,"parameters":dict(zip(names,values)),"files":records},indent=2))
        print(f"Rendered {folder}: {len(records)} probes",flush=True)
if __name__=="__main__": main()
