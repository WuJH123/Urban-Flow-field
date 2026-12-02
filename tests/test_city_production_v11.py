"""Tests target real defect classes; engineering tests do not certify physics."""
import unittest,ast
from pathlib import Path
import numpy as np
import pandas as pd
from scripts.city_production_v11.image_math import homography_points,camera_dlt,ncc
from scripts.city_production_v11.source_vectors import unique_map
from scripts.city_production_v11.reconstruction import predict_at,visible_segments
from scripts.city_production_v11.motion import pose,project,advect,K
from shapely.geometry import box

class ScientificContracts(unittest.TestCase):
    def test_coordinate_duplicate_not_velocity_match(self):
        m,d=unique_map([[1,2],[3,4],[1,2]]);self.assertEqual(len(m),2);self.assertEqual(len(d),1)
    def test_homography_translation_cancels_displacement(self):
        p=np.array([[3.,4.],[4.,5.]]);H=np.array([[1,0,9],[0,1,7],[0,0,1]]);self.assertTrue(np.allclose(np.diff(homography_points(p,H),axis=0),np.diff(p,axis=0)))
    def test_dlt_roundtrip_independent_3d(self):
        rng=np.random.default_rng(45);xyz=rng.normal(size=(30,3));P=np.array([[100,0,60,20],[0,100,40,30],[0,0,1,9]]);a=np.c_[xyz,np.ones(30)]@P.T;uv=a[:,:2]/a[:,2,None];fit,rank,_=camera_dlt(xyz,uv);b=np.c_[xyz,np.ones(30)]@fit.T;self.assertTrue(np.allclose(uv,b[:,:2]/b[:,2,None]));self.assertGreaterEqual(rank,11)
    def test_dlt_rank_deficient_rejected(self):
        with self.assertRaises(ValueError):camera_dlt(np.zeros((8,3)),np.arange(16).reshape(8,2))
    def test_ncc_translation(self):
        import cv2
        rng=np.random.default_rng(3);a=rng.integers(0,255,(100,100),dtype='u1');b=cv2.warpAffine(a,np.float32([[1,0,3],[0,1,-2]]),(100,100));v,_=ncc(a,b,[[50,50]],24,12);self.assertTrue(np.allclose(v,[3,-2],atol=.1))
    def test_ncc_grid_boundary_is_missing(self):
        a=np.ones((80,80),'u1');v,_=ncc(a,a,[[2,2]],24,12);self.assertTrue(np.isnan(v).all())
    def test_camera_projection_metric_scale_ambiguity(self):
        C=np.array([1.,2.,3.]);R,t=pose(C,[5,2,0]);p=np.array([[5.,2.,0.]]);u,_=project(p,R,t);v,_=project(2*p,R,2*t);self.assertTrue(np.allclose(u,v))
    def test_RK2_midtime_and_substeps(self):
        class S:
            def values(self,p,t):
                v=np.zeros((len(p),6));v[:,2]=t;return v
        a=advect(S(),np.zeros((2,3)),2.,1.,.05);self.assertTrue(np.allclose(a[:,0],2.5))
    def test_actual_centroid_lake_control(self):
        p=Path(__file__).parents[1]/'city_production_v11/rive_de_gier/transient/C_H01_CENTROID_dx3_dt1_cfl0.9.npz'
        if not p.exists():self.skipTest('actual solver control unavailable')
        z=np.load(p);v=z['values'];wet=v[:,:,0]>.001;self.assertLess(float(np.linalg.norm(v[:,:,2:4],axis=2)[wet].max()),1e-8);self.assertEqual(float(np.ptp(v[0,v[0,:,0]>.001,1])),0.)
    def test_wall_blocks_interpolation(self):
        class S:polys=[box(4,0,6,8)];domain=box(0,0,10,10)
        self.assertFalse(visible_segments(S(),np.array([[2,2]]),np.array([[8,2]]))[0,0]);self.assertTrue(visible_segments(S(),np.array([[2,2]]),np.array([[3,2]]))[0,0])
    def test_causal_end_not_midpoint(self):
        o=pd.DataFrame([dict(available_time_s=2.,time_s=1.,world_x_m=0.,world_y_m=0.,u_surface_m_s=99.,v_surface_m_s=99.)]);p,_=predict_at(1.5,np.array([[0.,0.]]),np.zeros((1,2)),o,None,'CAUSAL','nearest',np.zeros(2),np.eye(2));self.assertTrue(np.isnan(p).all())
    def test_idw_multiple_query_vector_denominator(self):
        o=pd.DataFrame([dict(available_time_s=1.,time_s=.5,world_x_m=0.,world_y_m=0.,u_surface_m_s=3.,v_surface_m_s=4.,observation_id=0)]);p,_=predict_at(2.,np.array([[0.,0.],[1.,1.],[2.,2.]]),np.zeros((3,2)),o,None,'CAUSAL','idw',np.zeros(2),np.eye(2),np.ones((3,1),bool));self.assertTrue(np.allclose(p,[[3,4]]*3))
    def test_estimator_does_not_read_reference(self):
        text=(Path(__file__).parents[1]/'scripts/city_production_v11/motion.py').read_text(encoding='utf8');tree=ast.parse(text);fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='estimate');body=ast.get_source_segment(text,fn);self.assertNotIn("load(folder/'reference.npz')",body);self.assertNotIn('hydro[',body)
    def test_ambiguous_zero_not_unconditional_valid(self):
        text=(Path(__file__).parents[1]/'scripts/city_production_v11/source_vectors.py').read_text(encoding='utf8');self.assertIn('ZERO_AMBIGUOUS',text);self.assertIn('np.nan',text)

if __name__=='__main__':unittest.main()
