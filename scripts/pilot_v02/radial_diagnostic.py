"""A constrained radial-distortion sensitivity fit, not a calibrated camera model."""
from .common import *
from .geometry import fit
import cv2
from scipy.optimize import least_squares

def run():
 p=OUT/'calibration/washtreet/test4_cam1_candidate_controls.csv';d=pd.read_csv(p);pix=d[['pixel_col','pixel_row']].values;world=d[['world_X_m','world_Y_m']].values;hold=d.heldout.values;center=np.array([1920.,1080.]);scale=1920.
 initial,_=cv2.findHomography(world[~hold],(pix[~hold]-center)/scale,method=0);initial/=initial[2,2]
 def predict(params):
  h=np.r_[params[:8],1].reshape(3,3);q=np.c_[world,np.ones(len(world))]@h.T;q=q[:,:2]/q[:,2,None];r2=np.sum(q*q,axis=1);return q*(1+params[8]*r2+params[9]*r2*r2)[:,None]*scale+center
 def residual(params):return (predict(params)[~hold]-pix[~hold]).ravel()
 result=least_squares(residual,np.r_[initial.ravel()[:8],0.,0.],bounds=(np.r_[np.full(8,-np.inf),-.5,-.5],np.r_[np.full(8,np.inf),.5,.5]),max_nfev=2000)
 error=np.linalg.norm(predict(result.x)-pix,axis=1);dump(OUT/'calibration/washtreet/test4_radial_sensitivity.json',dict(status='SENSITIVITY_MODEL_NOT_INDEPENDENT_CAMERA_CALIBRATION',principal_point_fixed_px=center,normalization_scale_px=scale,homography_parameters=result.x[:8],radial_k1_k2=result.x[8:],training_rmse_px=float(np.sqrt(np.mean(error[~hold]**2))),heldout_rmse_px=float(np.sqrt(np.mean(error[hold]**2))),threshold_px=2,heldout_used_for_fitting=False,certified=False,reason='Single planar photo cannot independently identify camera intrinsics; no heldout velocity fitting, identity/survey/water-height checks remain.'))
 print('RADIAL_HOLDOUT_RMSE',np.sqrt(np.mean(error[hold]**2)))

if __name__=='__main__':run()
