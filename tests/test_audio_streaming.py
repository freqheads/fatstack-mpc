"""Check streaming comparisons with a host that mutates its input buffer."""
import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
from types import ModuleType, SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import compare


class StreamingComparisons(unittest.TestCase):
    def test_one_probe_at_a_time_preserves_identical_inputs_and_only_json(self):
        events=[]
        class Plugin:
            def __init__(self):
                self.parameters={k:k for k in ('fatness','color','gain','output')}
                for key in self.parameters:setattr(self,key,0.)
            def process(self,x,*args,**kwargs):
                events.append('render')
                x*=.5  # A second plugin must still receive the original probe.
                return x
        pedalboard=ModuleType('pedalboard')
        pedalboard.load_plugin=lambda *args,**kwargs:Plugin()
        generate=compare.probe
        def probe(name):
            events.append('generate')
            return generate(name)
        with tempfile.TemporaryDirectory() as folder:
            args=SimpleNamespace(reference_plugin='reference.vst3',candidate_plugin='candidate.vst3',
                reference_name=None,candidate_name=None,reference_params=['fatness','color','gain'],
                candidate_params=['fatness','color','gain'],reference_scale=100,candidate_scale=100,
                list=False,confirm_gain_db=True,fatness=[25],color=[50],gain=[0],inputs=None,
                candidate_output_param='output',out=Path(folder),overwrite=False)
            with patch.dict(sys.modules,{'pedalboard':pedalboard}),patch.object(compare,'probe',probe),\
                 patch.object(compare.wavfile,'write',side_effect=AssertionError('Saved test audio')),\
                 contextlib.redirect_stdout(io.StringIO()):
                compare.compare_plugins(args)
            self.assertEqual(events,['generate','render','render']*len(compare.PROBE_NAMES))
            files=[p for p in Path(folder).rglob('*') if p.is_file()]
            self.assertTrue(all(p.suffix=='.json' for p in files))
            reports=list((Path(folder)/'reports').glob('*.json'))
            self.assertEqual(len(reports),1)
            rows=json.loads(reports[0].read_text())
            self.assertEqual(len(rows),len(compare.PROBE_NAMES))
            for row in rows:
                self.assertEqual(row['reference_rms_db'],row['candidate_rms_db'])
                self.assertEqual(row['reference_peak_db'],row['candidate_peak_db'])
            for role in ('reference','candidate'):
                metadata=json.loads((Path(folder)/role/'F25_C50_G0/manifest.json').read_text())
                self.assertEqual(metadata['parameters']['fatness'],25)
                self.assertEqual(metadata['parameters']['gain'],0)


if __name__=='__main__':unittest.main()
