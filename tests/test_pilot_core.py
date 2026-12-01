from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np
import cv2
import pytest
from scripts.pilot.core import project, unproject, motion, interpolate, interval_mean

def test_projection_image_axes_and_independent_control_points():
    k=np.array([[.2,0,0,-5],[0,.25,0,0],[0,0,1,0],[0,0,0,1.]])
    xyz=np.array([[25,0,2],[26,1,2],[24,-1,2.]])
    pixels=project(xyz,k,1000,800)
    np.testing.assert_allclose(pixels,[[500,400],[600,300],[400,500]])
    np.testing.assert_allclose(unproject(pixels,k,1000,800,z=2),xyz[:,:2])

def test_perspective_inverse_with_nonzero_height():
    k=np.array([[1,0,0,0],[0,1,0,0],[0,0,1,0],[0,0,.5,1.]])
    xy=np.array([[.1,.2],[-.1,.3]])
    np.testing.assert_allclose(unproject(project(np.c_[xy,np.ones(2)*.7],k,100,80),k,100,80,.7),xy)

@pytest.mark.parametrize('method',['openpiv','farneback'])
def test_motion_preserves_pixel_displacement_sign(method):
    rng=np.random.default_rng(122)
    a=cv2.GaussianBlur(rng.integers(0,256,(192,192),dtype=np.uint8),(3,3),0)
    b=cv2.warpAffine(a,np.float32([[1,0,4],[0,1,-3]]),(192,192),borderMode=cv2.BORDER_REFLECT)
    x,y,u,v,q=motion(a,b,method,48,24)
    central=(x>48)&(x<144)&(y>48)&(y<144)
    np.testing.assert_allclose([np.nanmedian(u[central]),np.nanmedian(v[central])],[4,-3],atol=.2)

def test_idw_does_not_use_heldout_values_and_respects_components():
    coords=np.array([[0,0],[1,0],[2,0],[3,0.]])
    values=np.array([[2,1],[999,999],[4,3],[7,6.]])
    observed=np.array([True,False,True,False])
    labels=np.array([1,1,1,2])
    pred=interpolate(coords,values,observed,coords,labels,labels,method='idw')
    np.testing.assert_allclose(pred[1],[3,2])
    assert np.isnan(pred[3]).all()

def test_rbf_recovers_affine_field_on_heldout_points():
    x,y=np.meshgrid(np.arange(5.),np.arange(5.));xy=np.c_[x.ravel(),y.ravel()]
    values=np.c_[2*xy[:,0]+xy[:,1],xy[:,0]-xy[:,1]]
    obs=np.ones(len(xy),bool);obs[12]=False
    pred=interpolate(xy,values,obs,xy,method='rbf')
    np.testing.assert_allclose(pred[12],values[12],atol=1e-6)

def test_interval_means_use_overlap_and_preserve_missing():
    starts=np.array([0.,.8]);ends=np.array([.8,1.2])
    values=np.array([[2,np.nan],[6,np.nan]])
    result,coverage=interval_mean(starts,ends,values,0.,1.)
    np.testing.assert_allclose(result[0],2.8)
    assert np.isnan(result[1]);np.testing.assert_allclose(coverage,[1.,0.])
