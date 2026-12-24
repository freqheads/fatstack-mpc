from pathlib import Path
import subprocess,shutil
p=Path(__file__).resolve().parent
w=Path('/private/tmp/fatstack-r3-052');w.mkdir(exist_ok=True)
subprocess.run(['python3',str(p/'prepare.py')],check=True)
shutil.copy(p/'contracts.cpp',w/'contracts.cpp')
subprocess.run(['python3',str(p/'build.py')],check=True)
