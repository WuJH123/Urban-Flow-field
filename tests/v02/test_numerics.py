from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
import numpy as np
from scripts.pilot_v02.numerics import metrics,aggregate,interpolate

def test_metrics_component_rmse_and_roi_denominator():
 p=np.array([[2.,0],[0,3],[100,100]]);r=np.array([[1.,0],[0,1],[1,1.]])
 d=metrics(p,r,np.array([True,True,False]),roi=np.array([True,True,False]))
 assert d['n']==2
 np.testing.assert_allclose(d['epe'],1.5)
 np.testing.assert_allclose(d['component_rmse'],[np.sqrt(.5),np.sqrt(2)])
 assert d['roi_coverage']==1

def test_aggregate_clips_tail_and_rejects_insufficient_support():
 v=np.array([[[2.,1.]],[[4.,3.]]])
 out=aggregate(np.array([0.,.8]),np.array([.8,1.2]),v,np.array([0.,1.]),1.,.8)
 assert out['t_end'][-1]==1.2
 np.testing.assert_allclose(out['velocity'][0,0],[2.4,1.4])
 assert out['support_fraction'][1,0,0]==1

def test_rbf_fallback_is_reported_and_no_holdout_values_used():
 xy=np.array([[0.,0],[1,0],[2,0],[3,0]])
 v=np.array([[2.,1],[999,999],[4,3],[7,9]])
 obs=np.array([True,False,True,False])
 p,actual=interpolate(xy,v,obs,xy,method='rbf')
 assert actual=='idw_fallback_rank_deficient'
 np.testing.assert_allclose(p[1],[3,2])
