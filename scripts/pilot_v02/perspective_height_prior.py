"""Source-reported mean/range water elevation: conditional SI sensitivity, not dense truth."""
from .common import *
from .numerics import metrics
from scripts.pilot.core import unproject
from scripts.pilot.pipeline import camera
from scipy.interpolate import RegularGridInterpolator
import xarray as xr

def run():
 folder=OUT/'references/perspective_source_height_prior';folder.mkdir(parents=True,exist_ok=True);ref=np.load(V01/'references/bodart_unique.npz');xy=ref['xy'];vel=ref['velocity'];xx=np.unique(xy[:,0]);yy=np.unique(xy[:,1]);order=np.lexsort((xy[:,1],xy[:,0]));fields=vel[:,order].reshape(len(vel),len(xx),len(yy),2);rows=[]
 for case in ['02_cloudy','02_sunny']:
  k,w,h,_=camera(case)
  for method in ['openpiv','farneback']:
   ds=xr.open_zarr(OUT/'velocity_fields'/(case+'_pixel_only')/method/'pairs.zarr').load();pixel=np.c_[ds.pixel_x.values.ravel(),ds.pixel_y.values.ravel()];dt=(ds.t_end-ds.t_start).values;flow=ds.raw_velocity.values.reshape(len(dt),-1,2)*dt[:,None,None];test=ds.t_start.values>=2
   for z in [.407,.428,.447]:
    world=unproject(pixel,k,w,h,z);end=unproject((pixel[None]+flow).reshape(-1,2),k,w,h,z).reshape(flow.shape);estimate=(end-world[None])/dt[:,None,None];reference=np.stack([RegularGridInterpolator((xx,yy),f,bounds_error=False,fill_value=np.nan)(world) for f in fields]);valid=ds.valid.values.reshape(len(dt),-1)&np.isfinite(reference).all(-1)&np.isfinite(estimate).all(-1);m=metrics(estimate[test],reference[test],valid[test]);m.update(case=case,method=method,assumed_water_plane_z_m=z,scope='held_out_test',status='SOURCE_PRIOR_CONDITIONAL_NOT_DENSE_ELEVATION_TRUTH',pairing='S2_CONDITIONAL_EULERIAN_TIME',reference_class='C',height_fitted_to_errors=False);rows.append(m);np.savez_compressed(folder/f'{case}_{method}_z{z:g}.npz',prediction=estimate,reference=reference,valid=valid,world_xy=world,source_pixel_xy=pixel,t_start=ds.t_start.values,t_end=ds.t_end.values,assumed_z_m=z)
 table(OUT/'validation/perspective_source_height_sensitivity.csv',rows);dump(OUT/'validation/perspective_height_evidence_update.json',dict(source='https://agupubs.onlinelibrary.wiley.com/doi/full/10.1029/2022WR032251',section='2.5, reported mesh water levels',source_mean_water_z_m=.428,source_range_m=[.407,.447],source_standard_deviation_m=.0095,source_version_bridge='v3 README states same fluid simulation as article; world vertical origin agrees with camera/domain and GRP metadata',status='MEAN_AND_RANGE_SOURCE_SUPPORTED_TIME_RESOLVED_Z_NOT_IDENTIFIED',height_values_selected_before_error_evaluation=True,what_changed='Full primary methods confirm elevation statistics exist; earlier statement that no elevation information exists is superseded. Exact Z(x,y,t) remains absent from small video package.',physical_claim='SI estimates are conditional on flat source mean plane; range is sensitivity, not confidence interval. Main perspective benchmark remains native image space.',raw_large_simulation_downloaded=False))

if __name__=='__main__':run()
