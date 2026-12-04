import unittest,json
import numpy as np,pandas as pd
from ceus_final.engineering_implications.src.common import OUT,context,load,take,union_duration,V22,FINAL
from ceus_final.engineering_implications.src.experiments import Updater,pools
from ceus_v22.src.value_core import predict

class EngineeringTests(unittest.TestCase):
 def test_nested_prefixes(self):
  q=pd.DataFrame({'node_id':range(120)});self.assertTrue(set(take(q,15).node_id)<=set(take(q,30).node_id));self.assertTrue(set(take(q,60).node_id)<=set(take(q,120).node_id))
 def test_overlapping_intervals_not_double_counted(self):self.assertAlmostEqual(union_duration([0,.1,1],[.25,.35,1.25]),.6)
 def test_updater_frozen_V1_V2_exact(self):
  case=dict(history='H08',kind='roughness',id='H08_roughness');z,dom=context(case);q=take(pools(case,z,dom)['moving'],15);up=Updater(z,dom)
  for method in ['V1','V2']:
   expected,_=predict(z['background'],z['ensemble'],z['xy'],z['times'],q,z['weights'],up.geo,up.model,method);self.assertTrue(np.allclose(up.run(q,method),expected,rtol=1e-10,atol=1e-10))
 def test_true_input_reference_not_in_updater_contract(self):
  case=dict(history='H08',kind='roughness',id='H08_roughness');z,dom=context(case);q=take(pools(case,z,dom)['moving'],15);up=Updater(z,dom);p=up.run(q);zz=dict(z,reference=z['reference']*1000);other=Updater(zz,dom);self.assertTrue(np.array_equal(p,other.run(q)))
 def test_global_index_no_case_collision(self):
  d=pd.read_csv(OUT/'tables/mixed_sensing_all_results.csv');self.assertTrue(d.configuration_id.is_unique);self.assertTrue(d.prediction_file.is_unique)
 def test_street_component_ids_portable_in_public_parquet(self):
  d=pd.read_parquet(OUT/'tables/street_segment_reconstruction_metrics.parquet');self.assertIn('graph_component_ids',d);self.assertTrue(pd.api.types.is_string_dtype(d.graph_component_ids.dtype));self.assertTrue(d.graph_component_ids.notna().all())
 def test_J_metadata_identity_recovered(self):
  case=dict(history='J01',kind='amplitude',id='J01_amplitude');z,dom=context(case);p=pools(case,z,dom);self.assertTrue(p['moving'].clip_id.notna().all());self.assertTrue(p['fixed'].accepted.all())
 def test_historical_J_full_pool_reproduction(self):
  case=dict(history='J01',kind='amplitude',id='J01_amplitude');z,dom=context(case);pool=pools(case,z,dom);up=Updater(z,dom)
  for st in ['fixed','moving']:
   old=load(FINAL/f'experiments/independent/J01_amplitude_{st}_empirical.npz');self.assertTrue(np.allclose(up.run(pool[st],'V2'),old['V2'],rtol=1e-9,atol=1e-9))

if __name__=='__main__':unittest.main()
