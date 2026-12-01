import numpy as np
from scripts.pilot_v02.sparse import frozen_mask,predict

def test_temporal_gap_cannot_be_filled_spatially():
 xy=np.array([[0.,0.],[1.,0.],[0.,1.]]);v=np.ones((5,3,2));obs=np.ones((5,3),bool);obs[2]=False
 p,actual=predict(xy,np.arange(5),v,obs,'idw',np.zeros((3,2)))
 assert np.isnan(p[2]).all()
 p,actual=predict(xy,np.arange(5),v,obs,'temporal_linear',np.zeros((3,2)))
 assert np.allclose(p[2],1)

def test_frozen_mask_does_not_depend_on_values():
 xy=np.array([[0.,0.],[1.,0.],[0.,1.],[1.,1.]])
 a=frozen_mask(xy,5,.2,'moving_fov',10);b=frozen_mask(xy,5,.2,'moving_fov',10)
 assert np.array_equal(a,b)

def test_prediction_ignores_hidden_values():
 xy=np.array([[0.,0.],[1.,0.],[0.,1.]]);v=np.ones((3,3,2));obs=np.ones((3,3),bool);obs[:,1]=False
 a,_=predict(xy,np.arange(3),v,obs,'spacetime_idw',np.zeros((3,2)));v[:,1]=1e8
 b,_=predict(xy,np.arange(3),v,obs,'spacetime_idw',np.zeros((3,2)))
 assert np.allclose(a,b)
