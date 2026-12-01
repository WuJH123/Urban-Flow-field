"""Audited metadata-only cache migration: derive global pixels from unchanged world points."""
from .common import *
from .production import project,camera
import xarray as xr,zarr

def run(cfg):
 records=[]
 for path in (OUT/'velocity_fields').glob('*/*/pairs.zarr'):
  ds=xr.open_zarr(path).load();name=ds.attrs['sequence']
  if name.startswith('liege'):continue
  world=np.stack([ds.world_x.values,ds.world_y.values],-1);velocity=ds.raw_velocity.values;before=hashlib.sha256(velocity.tobytes()).hexdigest()
  if name.startswith('01'):
   k,w,h,_=camera(name);pixels=project(np.c_[world.reshape(-1,2),np.zeros(world.shape[0]*world.shape[1])],k,w,h).reshape(world.shape)
  elif name.startswith('washtreet'):pixels=world/.001-1
  else:pixels=world.copy()
  group=zarr.open_group(str(path),mode='a');group['pixel_x'][:]=pixels[...,0];group['pixel_y'][:]=pixels[...,1];group.attrs['pixel_coordinate_status']='GLOBAL_SOURCE_COLUMN_ROW_RECONSTRUCTED_FROM_UNCHANGED_NATIVE_WORLD_POINTS';zarr.consolidate_metadata(str(path));after=hashlib.sha256(xr.open_zarr(path).raw_velocity.values.tobytes()).hexdigest();assert before==after
  native=OUT/'native_vectors'/f'{name}_{ds.attrs["method"]}.parquet';df=pd.read_parquet(native);df['source_pixel_column']=np.tile(pixels[...,0].ravel(),len(ds.time));df['source_pixel_row']=np.tile(pixels[...,1].ravel(),len(ds.time));table(native,df)
  records.append(dict(product=path.relative_to(OUT).as_posix(),raw_velocity_sha256_before=before,raw_velocity_sha256_after=after,raw_velocity_unchanged=True,reason='Local crop pixels were stored in source-pixel columns; inverse camera/known source rectification maps native world coordinates back to global source pixels. No visual estimates or references changed.'))
 # Equivalent regenerated global pixels are an explicit audited cache migration.
 for test in [1,4]:
  for label in cfg['washtreet']['rois']:
   marker=OUT/'metadata'/f'washtreet_test{test}_{label}_production.json'
   if marker.exists():
    record=json.loads(marker.read_text(encoding='utf8'));record['pre_migration_signature']=record['signature'];record['signature']=signature(cfg,[OUT/'sources/washtreet/frame_inventory.parquet',Path(__file__).with_name('production.py')]);record['migration']='repair_pixel_provenance.py; unchanged raw velocities independently hashed';dump(marker,record)
 for case in cfg['bodart']['orthographic']:
  marker=OUT/'metadata'/(case+'_production.json')
  if marker.exists():
   record=json.loads(marker.read_text(encoding='utf8'));record['pre_migration_signature']=record['signature'];record['signature']=signature(cfg,[ARTICLE/(case+'.mp4'),Path(__file__).with_name('production.py')]);record['migration']='source-pixel metadata correction; no numerical velocity change';dump(marker,record)
 for case in cfg['bodart']['perspective']:
  marker=OUT/'metadata'/(case+'_pixel_production.json')
  if marker.exists():
   record=json.loads(marker.read_text(encoding='utf8'));record['pre_migration_signature']=record['signature'];record['signature']=signature(cfg,[ARTICLE/(case+'.mp4'),Path(__file__).with_name('production.py')]);record['migration']='source-pixel metadata correction; no numerical velocity change';dump(marker,record)
 dump(OUT/'audit/source_pixel_metadata_migration.json',records)

if __name__=='__main__':run(yaml.safe_load((ROOT/'configs/pilot_v02.yaml').read_text(encoding='utf8')))
