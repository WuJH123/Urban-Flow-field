import numpy as np
import pytest
from scripts.pilot_v02.liege import camera_dlt,project_camera

def test_3d_projection_predicts_heldout_elevations():
 rng=np.random.default_rng(10);xyz=rng.uniform(-1,1,(30,3));camera=np.array([[700,5,900,100],[0,720,500,200],[.02,.04,1,4.]])
 pixel=project_camera(xyz,camera);fit=camera_dlt(xyz[:24],pixel[:24]);prediction=project_camera(xyz[24:],fit)
 assert np.max(np.linalg.norm(prediction-pixel[24:],axis=-1))<1e-7

def test_planar_controls_do_not_certify_3d_camera():
 rng=np.random.default_rng(11);xyz=rng.uniform(-1,1,(20,3));xyz[:,2]=0
 with pytest.raises(ValueError):camera_dlt(xyz,rng.uniform(0,500,(20,2)))
