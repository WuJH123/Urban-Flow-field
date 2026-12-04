import unittest
import numpy as np
from ceus_final.src.core import decomposition

class ScientificContracts(unittest.TestCase):
    def test_perfect_update_and_overshoot(self):
        b=np.zeros((3,2));r=np.ones((3,2));w=np.array([1,2,3]);good=decomposition(b,r,r,w);bad=decomposition(b,r,3*r,w)
        self.assertAlmostEqual(good['G_MSE'],1);self.assertLess(bad['G_MSE'],0)
    def test_zero_norm_keeps_undefined_ratios(self):
        z=np.zeros((3,2));d=decomposition(z,z,z,np.ones(3));self.assertTrue(np.isnan(d['q']));self.assertTrue(np.isnan(d['alignment']));self.assertEqual(d['absolute_squared_gain_m2_s2'],0)
    def test_nan_is_not_zero_observation(self):
        z=np.zeros((3,2));r=np.ones((3,2));p=r.copy();p[1]=np.nan;d=decomposition(z,r,p,np.ones(3));self.assertEqual(d['n_support'],2)
    def test_scalar_anchor_not_full_2d_identifiability(self):
        H=np.tile(np.eye(3),(2,1));Z=np.repeat(np.eye(2),3,axis=0);D=np.kron(np.c_[H,Z],np.eye(2));A=np.zeros((1,10));A[0,0]=1;self.assertEqual(10-np.linalg.matrix_rank(D),2);self.assertEqual(10-np.linalg.matrix_rank(np.r_[D,A]),1)
    def test_direction_is_not_sufficient(self):
        b=np.zeros((2,2));r=np.ones((2,2));small=decomposition(b,r,.1*r,np.ones(2));large=decomposition(b,r,3*r,np.ones(2));self.assertAlmostEqual(small['alignment'],large['alignment']);self.assertGreater(small['G_MSE'],large['G_MSE'])
    def test_weight_scale_invariance(self):
        b=np.zeros((2,2));r=np.array([[1,2],[3,4]]);p=.4*r;self.assertAlmostEqual(decomposition(b,r,p,np.array([1,2]))['G_MSE'],decomposition(b,r,p,np.array([10,20]))['G_MSE'])

if __name__=='__main__':unittest.main()
