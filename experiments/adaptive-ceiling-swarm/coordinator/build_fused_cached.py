"""Private Fatstack integration of worker014's fused route and022's safe cache.

Ceiling8 proof candidate only; no production/state/UI integration is implied.
"""
import difflib
import json
from pathlib import Path
import shutil
import subprocess

from dsp_lab.provenance import sha256, write_json

HERE = Path(__file__).resolve().parent
CAMPAIGN = HERE.parent
OUT = Path('/private/tmp/fatstack-swarm-fused-cached')
SOURCE = Path('/private/tmp/fatstack-swarm-014/src')
OUT.mkdir(exist_ok=True)
shutil.copytree(SOURCE, OUT/'src', dirs_exist_ok=True)
header = OUT/'src/LimiterIsland.h'
original = header.read_text()
text = original.replace('    void warm(int target) {',
    '    unsigned certificateCalls=0; double certificatePeak=0; float certificateKnee=1;\n    void warm(int target) {')
text = text.replace('double peak=0;float knee=1;',
    'const bool rescan=(certificateCalls++ % 8)==0;\n        double peak=rescan?0:certificatePeak;float knee=rescan?1:certificateKnee;')
text = text.replace('for(std::uint64_t back=1;back<=std::min<std::uint64_t>(80,cursor);++back)',
    'if(rescan) for(std::uint64_t back=1;back<=std::min<std::uint64_t>(80,cursor);++back)')
text = text.replace('        const bool linear=peak*interpolationBound',
    '        certificatePeak=peak;certificateKnee=knee;\n        const bool linear=peak*interpolationBound')
text = text.replace('        remaining=writeOffset=0;safeFrames=',
    '        certificateCalls=0;certificatePeak=0;certificateKnee=1;\n        remaining=writeOffset=0;safeFrames=')
assert text != original and text.count('certificateCalls=0') == 2
header.write_text(text)
patch = ''.join(difflib.unified_diff(original.splitlines(True), text.splitlines(True),
    fromfile='a/worker014/LimiterIsland.h', tofile='b/fused-cached/LimiterIsland.h'))
(HERE/'fused-cached.patch').write_text(patch)
record = json.loads((CAMPAIGN/'agents/014/result.json').read_text())
command = [value.replace('/private/tmp/fatstack-swarm-014/', str(OUT)+'/')
           for value in record['commands'][0]]
subprocess.run(command, check=True, capture_output=True)
write_json(HERE/'fused-cached-build.json', {
    'status': 'private_candidate_built', 'command': command,
    'depends_on': ['agents/014/run.py', 'agents/022/candidate.patch'],
    'original_header_sha256': sha256(SOURCE/'LimiterIsland.h'),
    'header_sha256': sha256(header), 'binary_sha256': sha256(OUT/'fused.dylib'),
    'recipe_sha256': sha256(Path(__file__)),
    'limits': ['Ceiling8 only; no state dispatch or final product semantics.',
               'All current samples checked; historic maxima/minima retained conservatively between rescans.',
               'No quality or CPU verdict from a successful build.']})
print(OUT/'fused.dylib')
