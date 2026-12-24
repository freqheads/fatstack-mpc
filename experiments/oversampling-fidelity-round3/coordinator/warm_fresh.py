"""Untimed measured-window checks for all frozen093 inputs using the existing host."""
from pathlib import Path
import importlib.util
import json
import math
import sys
import callback_candidates
from dsp_lab.provenance import sha256, write_json

HERE = Path(__file__).resolve().parent
OUT = Path('/private/tmp/fatstack-r3-fresh-warm')
REPORT = HERE / 'results/fresh-warm.json'
if OUT.exists() or REPORT.exists():
    raise SystemExit('Fresh warm validation output required')
OUT.mkdir()
source = HERE.parent / 'agents/093/recipes.py'
spec = importlib.util.spec_from_file_location('warm093', source)
recipes = importlib.util.module_from_spec(spec)
spec.loader.exec_module(recipes)
rows = []
try:
    for name in recipes.NAMES:
        for block in [128, 511]:
            dest = OUT / (name + '-' + str(block))
            sys.argv = [str(Path(callback_candidates.__file__)), '--untimed', '--output', str(dest), '--block', str(block), '--callbacks', str(math.ceil(recipes.FRAMES / block))]
            for candidate, stage in [('post_balanced', 'post-balanced'), ('post_contiguous', 'post-contiguous')]:
                sys.argv += ['--candidate', candidate + '=/private/tmp/fatstack-r3-' + stage + '/adaptive.dylib', '--fixed', candidate + '=/private/tmp/fatstack-r3-' + stage + '/fixed.dylib']
            callback_candidates.main(input_recipe=lambda: recipes.workload(name, 48000), input_source=source, input_label=name)
            data = json.loads((dest / 'summary.json').read_text())
            for candidate in ['post_balanced', 'post_contiguous']:
                rows.append({'workload': name, 'block': block, 'candidate': candidate, 'metrics': data['cases'][candidate]['warm_vs_own_fixed'], 'measured_start_cursor': data['cases'][candidate]['trace']['measured_start_cursor'], 'summary': str(dest / 'summary.json'), 'summary_sha256': sha256(dest / 'summary.json'), 'input_sha256': data['input_sha256']})
    status = 'complete'
except Exception:
    status = 'failed'
    raise
finally:
    write_json(REPORT, {'status': status, 'timings_run': False, 'cases': rows, 'recipe_sha256': sha256(Path(__file__)), 'fixture_recipe_sha256': sha256(source), 'callback_recipe_sha256': sha256(Path(callback_candidates.__file__)), 'scope': 'One complete cyclic measured window after the same3clips+64callbacks as paired CPU. Actual released1x also executed as an untimed control; own-fixed8 quality comparisons retained without filtering failures.', 'limits': ['This is warm same-factor preservation, not independent fidelity or listening acceptance.', 'All cold093 failures remain; warm and cold schedules are different evidence.', 'No clocks were enabled. Raw zero timing fields are placeholders, not observations.']})
