import unittest,inspect
import numpy as np,pandas as pd
from shapely.geometry import Polygon
from ceus_v22.src.value_core import predict,geometry_cache,integrated_sample

class ValueTests(unittest.TestCase):
 def test_trace_acceleration_equals_full_second_moment(self):
  rng=np.random.default_rng(1);F=rng.normal(size=(9,5));B=F@F.T;H=rng.normal(size=(4,9));R=np.diag([.2,.3,.4,.5]);Bt=B@H.T;Bs=H@B@H.T;jitter=1e-8;K=np.linalg.solve(Bs+R+jitter*np.eye(4),Bt.T).T;w=np.arange(1.,10.);w/=w.sum();a=np.sum(w[:,None]*K*Bt);r=np.sum(w[:,None]*(K@R)*K);b=a-r-jitter*np.sum(w[:,None]*K*K)
  for rho in [-.5,0,.5]:
   brute=2*(1-rho)*a-np.sum(w[:,None]*(K@((1-rho)**2*Bs+R))*K);fast=2*(1-rho)*a-(1-rho)**2*b-r;self.assertAlmostEqual(brute,fast,places=10)
 def test_integrated_support_not_midpoint_sample_count(self):
  f=np.zeros((3,1,2));f[:,0,0]=[0,2,4];v=integrated_sample(f,np.array([0.,2.,4.]),np.array([1.]),np.array([3.]),np.array([0]));self.assertAlmostEqual(v[0,0],2.)
 def test_reference_not_in_prediction_interface(self):
  self.assertNotIn('reference',inspect.signature(predict).parameters);self.assertNotIn('target',inspect.signature(predict).parameters)
 def fixture(self):
  xy=np.array([[.2,.2],[.8,.2],[.2,.8],[.8,.8]]);b=np.ones((3,4,2))*.1;ens=np.stack([b*.8,b,b*1.2]);g=geometry_cache(xy,Polygon([(0,0),(1,0),(1,1),(0,1)]),.4);q=pd.DataFrame(dict(node_id=[0,3],t_start_s=[.2,1.2],t_end_s=[.4,1.4],clip_id=['a','b'],correlation=[.7,.9],u_surface_m_s=[.15,.2],v_surface_m_s=[.1,.1]));m=dict(time_length_s=10,ensemble_shrinkage=.25,variance=[.01,.01],shared=[.005,.005],bias=[0,0],bias_uncertainty=[.01,.01],bins=[],correlation_sensitivity=[-.5,0,.5]);return b,ens,xy,np.array([0.,1.,2.]),q,np.ones((3,4)),g,m
 def test_truth_columns_have_no_influence(self):
  args=list(self.fixture());p,s=predict(*args);args[4]=args[4].assign(test_error=10000,reference_u=99999,reference_wet=False);pp,ss=predict(*args);np.testing.assert_array_equal(p,pp);self.assertEqual(s,ss)
 def test_no_probability_claim(self):
  _,s=predict(*self.fixture());self.assertFalse(s['model_probability_calibrated'])
 def test_prediction_changes_with_observation_not_reference(self):
  a=list(self.fixture());p,_=predict(*a);a[4]=a[4].copy();a[4]['u_surface_m_s']+=.2;q,_=predict(*a);self.assertGreater(np.max(abs(p-q)),0)
 def test_full_BFH_support_observed_values_are_not_zero_filled(self):
  from ceus_v22.src.real_support import bfh_data
  for phi in [0,50,100]:
   t,l,r,b=bfh_data(phi,'zero',1.,0);self.assertTrue(np.isfinite(r).all());self.assertGreater(t.max(),290);self.assertEqual(len(r),len(b))

if __name__=='__main__':unittest.main()
