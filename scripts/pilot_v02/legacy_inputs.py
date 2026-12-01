"""Small read-only v0.1 audit inputs so its cited failures can be recomputed standalone."""
from .common import *
import xarray as xr,shutil

def export():
 folder=OUT/'references/v01_audit';folder.mkdir(parents=True,exist_ok=True);shutil.copyfile(V01/'references/bodart_unique.npz',folder/'original_simulation_reference.npz')
 for case in ['01_particles','01_mesh']:
  for method in ['openpiv','farneback']:
   ds=xr.open_zarr(V01/'velocity_fields'/case/method/'pairs.zarr').load();np.savez_compressed(folder/(case+'_'+method+'.npz'),prediction=ds.raw_velocity.values,reference_stored=ds.reference.values,valid=ds.valid.values,roi=ds.water_mask.values,xy=np.stack([ds.world_x.values,ds.world_y.values],-1),t_start=ds.t_start.values,t_end=ds.t_end.values,scale_m_per_pixel=ds.attrs['scale_m_per_pixel'],reference_class='C',new_estimate_class='D',historical_v01_read_only=True)
 dump(folder/'README.json',dict(purpose='Standalone recomputation of four v0.1 error rows cited by v0.2 audit; original simulation reference copied with attribution',time_convention='same explicitly conditional forward-field_i as original pilot',historical_files_modified=False))

if __name__=='__main__':export()
