import unittest
import numpy as np
import tempfile
from pathlib import Path
import xarray as xr
from scripts.local_validation_v1.reconstruction import clear,predict
from scripts.local_validation_v1.render3d import project,backproject,K

class PhysicalSemantics(unittest.TestCase):
    def test_chunk_cache_invalidates_on_change_or_missing(self):
        from run_local_validation_v1 import artifact_signature
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp)/'zarr';folder.mkdir();p=folder/'chunk0';p.write_bytes(b'123');first=artifact_signature(folder);p.write_bytes(b'124');self.assertNotEqual(first,artifact_signature(folder));p.unlink();self.assertIsNone(artifact_signature(folder))
    def test_wall_parallel_boundary_is_not_a_clear_link(self):
        self.assertFalse(bool(clear(np.array([5.,1.]),np.array([5.,3.]))))

    def test_wall_crossing_and_same_side(self):
        self.assertFalse(bool(clear(np.array([4.,2.]),np.array([8.,2.]))))
        self.assertTrue(bool(clear(np.array([3.,1.]),np.array([4.,3.]))))

    def test_metric_projection_roundtrip(self):
        R=np.diag([1.,-1.,-1.]);t=np.array([0.,0.,2.]);p=np.array([[.1,.2,.03],[-.2,.1,.03]])
        uv,_=project(p,R,t)
        np.testing.assert_allclose(backproject(uv,R,t,.03),p,atol=1e-12)

    def test_monocular_scale_ambiguity(self):
        p=np.array([[1.,2.,.1],[2.,1.,.1]]);R=np.diag([1.,-1.,-1.]);t=np.array([0.,0.,3.])
        uv,_=project(p,R,t);scaled,_=project(2*p,R,2*t)
        np.testing.assert_allclose(uv,scaled,atol=1e-12)

    def test_causal_future_values_cannot_change_past(self):
        xy=np.array([[1.,1.],[2.,1.],[3.,1.]]);t=np.array([.4,.8,1.2]);v=np.ones((3,3,2));m=np.ones((3,3),bool);m[:,1]=False;b=np.zeros_like(v)
        for method in ['nearest','idw','rbf','spacetime_idw','temporal_linear','background_update']:
            a=predict(xy,t,v,m,b,method,'CAUSAL');v2=v.copy();v2[2]=1000
            c=predict(xy,t,v2,m,b,method,'CAUSAL')
            np.testing.assert_allclose(a[:2],c[:2],equal_nan=True,err_msg=method)

    def test_observed_noisy_values_never_overwritten_with_truth(self):
        xy=np.array([[1.,1.],[2.,1.]]);v=np.full((2,2,2),7.);mask=np.array([[True,False],[True,False]]);bg=np.zeros_like(v)
        for method in ['idw','background_update']:
            result=predict(xy,np.array([.4,.8]),v,mask,bg,method,'CAUSAL')
            np.testing.assert_array_equal(result[mask],v[mask])

    def test_window_real_end_missing_not_zero(self):
        from scripts.local_validation_v1.temporal import aggregate
        d=xr.Dataset(dict(velocity=(('time','node','component'),np.array([[[1.,2.]],[[np.nan,np.nan]],[[3.,4.]]])),t_start=('time',[0.,.04,.08]),t_end=('time',[.04,.08,.12]),world_xy=(('node','component'),[[1.,1.]])))
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'v.zarr';aggregate(d,p,'case',[1]);a=xr.open_zarr(p,group='case/window_1s').load();self.assertAlmostEqual(float(a.t_end.values[0]),.12);self.assertAlmostEqual(float(a.valid_duration_s.values[0,0]),.08,places=7);np.testing.assert_allclose(a.velocity.values[0,0],[2.,3.]);self.assertAlmostEqual(float(a.time_support_fraction.values[0,0]),2/3,places=6)

    def test_overlapping_support_cannot_be_double_counted(self):
        from scripts.local_validation_v1.temporal import aggregate
        d=xr.Dataset(dict(velocity=(('time','node','component'),np.ones((2,1,2))),t_start=('time',[0.,.04]),t_end=('time',[.08,.12]),world_xy=(('node','component'),[[1.,1.]])))
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):aggregate(d,Path(tmp)/'bad.zarr','case',[1])

if __name__=='__main__':unittest.main()
