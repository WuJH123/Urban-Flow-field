import numpy as np
from scripts.pilot_v02.geometry import fit

def test_holdout_cannot_affect_homography():
 p=np.array([[0,0,0,0],[10,0,1,0],[0,10,0,1],[10,10,1,1],[5,5,.5,.5]],float);hold=np.array([0,0,0,0,1],bool)
 h,e,r=fit(p,hold);assert r<1e-6
 p[4,0]+=8;g,e,r=fit(p,hold);assert np.allclose(h,g);assert r>7
