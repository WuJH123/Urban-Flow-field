import unittest
import numpy as np
import pandas as pd
import tempfile
from pathlib import Path
from unittest.mock import patch
from shapely.geometry import box
from ceus_v2.src.fusion import interval_weights,allowed,observation_operator
from ceus_v2.src.common import OUT

class ScientificContractTests(unittest.TestCase):
    def test_interval_linear_integral(self):
        t=np.array([0.,1.,2.,3.]);idx,w=interval_weights(t,.25,2.7);self.assertAlmostEqual(float(w@t[idx]),(.25+2.7)/2);self.assertAlmostEqual(w.sum(),1)
    def test_interval_constant_conserved(self):
        i,w=interval_weights(np.arange(10.),1.2,7.9);self.assertAlmostEqual(w@np.ones(len(i)),1)
    def test_nonpositive_duration_rejected(self):
        with self.assertRaises(ValueError):interval_weights(np.arange(3.),1,1)
    def test_extrapolation_rejected(self):
        with self.assertRaises(ValueError):interval_weights(np.arange(3.),-.1,1)
    def test_barrier_blocks_edge(self):self.assertFalse(allowed([.5,1],[2.5,1],(box(1,.5,2,1.5),box(0,0,3,3))))
    def test_same_water_region_allows_edge(self):self.assertTrue(allowed([.1,.1],[.5,.2],(box(1,1,2,2),box(0,0,3,3))))
    def test_H_does_not_need_reference(self):
        o=pd.DataFrame([dict(world_x_m=.2,world_y_m=.3,t_start_s=.2,t_end_s=.7,time_s=.45)]);H,q=observation_operator(o,np.array([[.1,.1],[.9,.1],[.1,.9],[.9,.9]]),np.array([0.,1.]),(box(2,2,3,3),box(0,0,1,1)));self.assertAlmostEqual(float(H.sum()),1);self.assertTrue(np.all(H.data>=0))
    def test_survey_holdout_no_self(self):
        d=pd.read_parquet(OUT/'experiments/vision/tweed_survey_holdout_predictions.parquet')
        for row in d[['survey','training_surveys']].drop_duplicates().itertuples():self.assertNotIn(row.survey,row.training_surveys.split(';'))
    def test_liege_flow_units(self):
        d=pd.read_csv(OUT/'tables/liege_instrument_summary.csv');self.assertTrue(np.allclose(d.inlet_total_m3_s,(d.QA+d.QB+d.QC)/3600))
    def test_interpolated_outputs_not_observation(self):
        import json
        j=json.loads((OUT/'validation/fusion_scope.json').read_text(encoding='utf8'));self.assertFalse(j['reference_wet_in_fusion']);self.assertIn('not claimed',j['online_prediction'])
    def test_checkpoint_detects_output_mutation(self):
        from ceus_v2.src import checkpoint as c
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);(root/'artifact.txt').write_text('actual measured input')
            with patch.object(c,'OUT',root),patch.object(c,'ARTIFACTS',{'test':['artifact.txt']}),patch.object(c,'fingerprint',return_value='frozen'):
                c.record('test');self.assertTrue(c.reusable('test'));(root/'artifact.txt').write_text('changed');self.assertFalse(c.reusable('test'))
    def test_checkpoint_rejects_incomplete_stage(self):
        from ceus_v2.src import checkpoint as c
        with tempfile.TemporaryDirectory() as tmp:
            with patch.object(c,'OUT',Path(tmp)),patch.object(c,'ARTIFACTS',{'test':['absent.npz']}):
                with self.assertRaises(ValueError):c.record('test')

if __name__=='__main__':unittest.main()
