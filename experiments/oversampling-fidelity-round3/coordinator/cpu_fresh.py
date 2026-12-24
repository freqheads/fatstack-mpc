"""Use the unchanged Fatstack paired timing loop for worker093's frozen profiles."""
from pathlib import Path
import importlib.util
import cpu

path = Path(__file__).resolve().parent.parent / 'agents/093/recipes.py'
spec = importlib.util.spec_from_file_location('frozen093', path)
recipes = importlib.util.module_from_spec(spec)
spec.loader.exec_module(recipes)
cpu.recipe = recipes
cpu.main(workload_names=list(recipes.NAMES),
         profile_description='All seven frozen093 asymmetric profiles. Cold own-fixed failures remain retained; warm measured-window validation is separate. No duty label is treated as actual executed-factor duty.',
         entry_recipe=__file__)
