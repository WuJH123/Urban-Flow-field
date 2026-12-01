import numpy as np
import pytest
from scripts.pilot_v03 import science

def test_union_support_not_double_counted():
    assert science.union_duration([0,.5,1],[1,1.5,2],0,2)==2
    assert science.union_duration([0,2],[1,3],.5,2.5)==1

def test_time_boundary_clips_tail():
    a=science.window_mean(np.array([0,.04]),np.array([.04,.08]),np.ones((2,1,2)),[0],60,.8)
    assert a['t_end'][0]==.08
    assert a['support_fraction'][0,0]==1

def test_overlap_has_unique_support():
    a=science.window_mean(np.array([0,.04]),np.array([.08,.12]),np.ones((2,1,2)),[0],1,.8)
    assert a['valid_duration_s'][0,0]==pytest.approx(.12)
    assert a['support_fraction'][0,0]==pytest.approx(1)

def test_unknown_water_does_not_certify():
    assert not science.eligible(True,-1,True)
    assert not science.eligible(False,1,True)
    assert science.eligible(True,1,True)

def test_physical_operator_rejects_depth_mean():
    with pytest.raises(ValueError): science.sensor_operator(np.ones((3,2)),[1,1,1],quantity='depth_average')
    assert science.sensor_operator(np.array([[3.,4.],[0,0]]),[1,0])==5

def test_radar_polygon_not_arbitrary_roi():
    p=np.array([[0,0],[1,0],[1,1],[0,1]])
    m=science.polygon_mask(np.array([[.5,.5],[2,2]]),p)
    assert m.tolist()==[True,False]

def test_invalid_control_identity_rejected():
    with pytest.raises(ValueError): science.assert_controls([1,1,2],[False,False,True])

def test_no_go_cannot_authorize_production():
    assert science.decision(core_short=False,instrument=True,second_facility=True,whitelist=3)=='GO_CONDITIONAL'
    assert science.decision(core_short=True,instrument=True,second_facility=True,whitelist=3)=='GO_FULL'

def test_two_pass_deforms_second_images():
    import cv2
    from scripts.pilot_v03 import piv
    rng=np.random.default_rng(7)
    a=cv2.GaussianBlur((rng.random((192,192))*255).astype('f4'),(3,3),.6)
    b=cv2.warpAffine(a,np.array([[1.,0,4.],[0,1.,-2.]]),(192,192),borderMode=cv2.BORDER_REFLECT)
    out=piv.two_pass(a,b,32)
    assert out['deformation_applied']
    assert np.nanmedian(out['flow'][2:-2,2:-2,0])==pytest.approx(4,abs=.3)
    assert np.nanmedian(out['flow'][2:-2,2:-2,1])==pytest.approx(-2,abs=.3)

def test_halo_backward_query_distinguishes_outside():
    from scripts.pilot_v03 import piv
    x,y=np.meshgrid(np.arange(8,73,8),np.arange(8,73,8))
    f=np.zeros(x.shape+(2,));f[...,0]=10
    err,outside=piv.backward_error(x,y,f,-f)
    assert outside[:,-1].all()
    assert (err[:,1:-2]==0).all()

def test_world_axis_projection_holdout():
    from scripts.pilot_v03.geometry import homography
    xy=np.array([[0,0],[1,0],[0,1],[1,1],[.3,.7],[.8,.2]],float)
    pixel=xy*np.array([100,200])+[30,50]
    hold=np.array([0,0,0,0,1,1],bool)
    h,p,w=homography(pixel,xy,hold)
    assert np.allclose(p,pixel,atol=1e-4)
    assert np.allclose(w,xy,atol=1e-6)

def test_stationary_pairs_are_not_imputed_motion():
    from scripts.pilot_v03.piv import pair
    r=pair(np.zeros((128,128)),np.zeros((128,128)),32)
    assert not r['valid'].any()

def test_overlapping_valid_missing_intervals_union():
    v=np.array([[[2.,0]],[[np.nan,np.nan]],[[4.,0]]])
    a=science.window_mean(np.array([0,.04,.08]),np.array([.08,.12,.16]),v,[0],1,.8)
    assert a['valid_duration_s'][0,0]==pytest.approx(.16)
    assert a['velocity'][0,0,0]==pytest.approx(3)

def test_obstacle_unknown_not_certified_as_all_water():
    assert not np.any(science.eligible(np.ones((3,3),bool),np.full((3,3),-1),True))
    water=np.ones((3,3),int);water[:,1]=0
    assert not science.eligible(True,water,True)[:,1].any()

def test_directional_sensor_operator_uses_declared_direction():
    assert science.sensor_operator(np.array([[3.,4.]]),[1],quantity='surface_component',direction=[1,0])==3
    with pytest.raises(ValueError):science.sensor_operator(np.ones((1,2)),[1],quantity='surface_component')

def test_offline_temporal_history_does_not_see_hidden_targets():
    from scripts.pilot_v02.sparse import predict
    xy=np.array([[0.,0.],[1,0.]])
    values=np.ones((4,2,2));obs=np.zeros((4,2),bool);obs[0]=True;obs[3]=True
    a,_=predict(xy,np.arange(4.),values,obs,'temporal_linear',np.zeros((2,2)))
    values[1:3]=1e10
    b,_=predict(xy,np.arange(4.),values,obs,'temporal_linear',np.zeros((2,2)))
    assert np.array_equal(a,b)

def test_fudaa_source_search_directions_from_manual():
    import cv2
    from scripts.pilot_v03.liege import correlate
    rng=np.random.default_rng(22);a=(rng.random((180,180))*255).astype('u1')
    b=cv2.warpAffine(a,np.array([[1.,0,-10.],[0,1.,-8.]]),(180,180))
    displacement,q=correlate(a,b,np.array([[90,90]]))
    assert displacement[0,0]==pytest.approx(-10,abs=.1)
    assert displacement[0,1]==pytest.approx(-8,abs=.1)

def test_mathematical_eighty_percent_not_rejected_by_binary_roundoff():
    starts=10+np.arange(25)/25;ends=starts+.04;v=np.ones((25,1,2));v[20:]=np.nan
    a=science.window_mean(starts,ends,v,[10.],1.,.8)
    assert np.isfinite(a['velocity']).all()
