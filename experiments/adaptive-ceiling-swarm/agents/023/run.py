from pathlib import Path
import subprocess,json,hashlib
here=Path(__file__).resolve().parent
stage=Path('/private/tmp/fatstack-swarm-023/dsp-lab')
stage.mkdir(parents=True,exist_ok=True)
subprocess.run(['patch','-p1','--forward','-i',str(here/'dsp-lab.patch')],cwd=stage,check=True)
cmd=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-fsanitize=address,undefined','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(stage/'src/dsp_lab/include'),str(here/'test.cpp'),'-o','/private/tmp/fatstack-swarm-023/test']
subprocess.run(cmd,check=True)
print(subprocess.check_output(['/private/tmp/fatstack-swarm-023/test'],text=True))
