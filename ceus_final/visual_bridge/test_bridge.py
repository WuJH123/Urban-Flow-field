import unittest,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
import run as r
import numpy as np
from scipy import sparse
from unittest.mock import patch

class BridgeTests(unittest.TestCase):
    def test_integrated_kernel_tensor_matches_dense(self):
        H=sparse.csr_matrix([[.1,.2,.3,.4],[.25,.25,.25,.25]])
        cs=np.array([[1,.2],[.2,1.]])
        ts=np.array([0.,2.]);ct=np.exp(-abs(ts[:,None]-ts)/10)
        with patch.object(r,'geometry_cache',return_value={'topology':cs}):
            actual=r.kernels(H,np.zeros((2,2)),ts,None,{'spatial_length_m':8,'time_length_s':10})
        np.testing.assert_allclose(actual,np.kron(ct,cs)@H.T.toarray(),atol=1e-14)
    def test_update_has_no_reference_argument(self):
        import inspect
        self.assertEqual(list(inspect.signature(r.apply).parameters),['K','H','bg','y','bias'])
        H=sparse.eye(2);bg=np.zeros((1,2,2));y=np.ones((2,2))
        p=r.apply([np.eye(2)*.2]*2,H,bg,y,[.1,.1]);np.testing.assert_allclose(p,.18)
    def test_alignment_energy_exact_identity(self):
        rng=np.random.default_rng(1);b=rng.normal(size=(3,4,2));ref=rng.normal(size=b.shape);p=rng.normal(size=b.shape);m=r.metrics(p,ref,b,np.ones((3,4)))
        self.assertLess(abs(m['identity_residual']),1e-14)
    def test_noise_clip_group_is_not_iid(self):
        import pandas as pd
        q=pd.DataFrame({'clip_id':['a','a','b'],'correlation':[.7]*3})
        model={'bias':[0,0],'variance':[1,1],'shared':[.2,.3],'bins':[{'lo':0,'hi':1.01,'variance':[1,2]}]}
        R=r.noise(q,model,True);self.assertEqual(R[0][0,1],.2);self.assertEqual(R[0][0,2],0)
    def test_no_velocity_control_is_exact_negative_bias_update(self):
        bg=np.arange(4,dtype=float).reshape(1,2,2);H=sparse.eye(2);K=[np.eye(2)*.3,np.eye(2)*.5];bias=np.array([-.2,.1]);y=H@bg.reshape(-1,2)
        p=r.apply(K,H,bg,y,bias);np.testing.assert_allclose((p-bg).reshape(-1,2),np.tile([.06,-.05],(2,1)),atol=1e-14)
        np.testing.assert_allclose(r.apply(K,H,bg,y+bias,bias),bg,atol=1e-14)

if __name__=='__main__':unittest.main()
