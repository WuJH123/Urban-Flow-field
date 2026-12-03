import unittest
import numpy as np,pandas as pd
from shapely.geometry import Polygon
from ceus_v21.src.kernels import graph,covariances
from ceus_v21.src.bfh import prediction
from ceus_v2.src.fusion import interval_weights,observation_operator

class PhysicalSupportTests(unittest.TestCase):
 def test_integrated_linear_signal(self):
  times=np.array([0.,2.,4.,6.]);ids,w=interval_weights(times,1,5);self.assertAlmostEqual(w.sum(),1);self.assertAlmostEqual(w@times[ids],3.)
 def test_reject_invalid_time_interval(self):
  for a,b in [(-1,1),(2,2),(2,9)]:
   with self.assertRaises(ValueError):interval_weights(np.arange(5.),a,b)
 def test_barrier_disconnects(self):
  p=Polygon([(0,0),(3,0),(3,3),(0,3)],holes=[[(1,0.01),(2,.01),(2,2.99),(1,2.99)]]);xy=np.array([[.5,1],[.5,2],[2.5,1],[2.5,2]]);a,_=graph(xy,p);self.assertEqual(a[:2,2:].nnz,0)
 def test_covariance_positive_and_disconnected(self):
  p=Polygon([(0,0),(3,0),(3,3),(0,3)],holes=[[(1,.01),(2,.01),(2,2.99),(1,2.99)]]);xy=np.array([[.5,1],[.5,2],[2.5,1],[2.5,2]]);k=covariances(xy,p,.2)['topology'];self.assertGreater(np.linalg.eigvalsh(k).min(),0);self.assertEqual(k[0,2],0)
 def test_future_data_does_not_change_past(self):
  t=np.arange(0.,40.,2);loc=np.zeros(len(t),int);r=np.sin(t/10);b=r*.8;ids=np.arange(len(t));changed=r.copy();changed[t+2>16]+=100
  for method in ['time_linear','gp','residual_update','topology_fusion']:
   p,_=prediction(method,t,loc,r,b,ids,10,.1,'CAUSAL');q,_=prediction(method,t,loc,changed,b,ids,10,.1,'CAUSAL');np.testing.assert_array_equal(p[t<=16],q[t<=16])
 def test_availability_is_end_of_source_support(self):
  t=np.array([0.,2.,4.]);r=np.array([10.,20.,30.]);p,_=prediction('time_linear',t,np.zeros(3),r,np.zeros(3),np.array([0,1,2]),10,.1,'CAUSAL');np.testing.assert_array_equal(p,[0.,10.,20.])
 def test_scalar_correlation_identity(self):
  b=np.array([-1.,1.,2.]);o=np.array([2.,-2.,1.]);w=.3;direct=np.mean(((1-w)*b+w*o)**2);formula=(1-w)**2*np.mean(b*b)+w*w*np.mean(o*o)+2*w*(1-w)*np.mean(b*o);self.assertAlmostEqual(direct,formula)
 def test_observation_interval_and_spatial_weights_normalized(self):
  from shapely.geometry import GeometryCollection
  q=pd.DataFrame([dict(world_x_m=.5,world_y_m=.5,t_start_s=.5,t_end_s=1.5,time_s=1)]);xy=np.array([[0,0],[0,1],[1,0],[1,1]]);H,ret=observation_operator(q,xy,np.array([0.,1.,2.]),(GeometryCollection(),Polygon([(-1,-1),(2,-1),(2,2),(-1,2)])));self.assertAlmostEqual(float(H.sum()),1);self.assertEqual(len(ret),1)

if __name__=='__main__':unittest.main()
