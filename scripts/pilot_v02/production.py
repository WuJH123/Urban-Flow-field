"""Streaming native visual estimates. SI claims remain conditional on geometry evidence."""
from .common import *
from .numerics import aggregate,metrics
import cv2,av,xarray as xr,tifffile,warnings
from scipy.ndimage import median_filter,uniform_filter
from scipy.interpolate import RegularGridInterpolator
from openpiv import pyprocess
from scripts.pilot.core import project,unproject
from scripts.pilot.pipeline import camera
cv2.setNumThreads(1)

def motion_pair(a,b,window=64,overlap=0,downscale=.5):
 x,y=pyprocess.get_coordinates(a.shape,window,overlap,center_on_field=True)
 u,v,q=pyprocess.extended_search_area_piv(a.astype('i4'),b.astype('i4'),window_size=window,overlap=overlap,dt=1,search_area_size=window,sig2noise_method='peak2peak',normalized_correlation=True)
 bu,bv,_=pyprocess.extended_search_area_piv(b.astype('i4'),a.astype('i4'),window_size=window,overlap=overlap,dt=1,search_area_size=window,sig2noise_method='peak2peak',normalized_correlation=True)
 # OpenPIV extraction starts at zero; coordinate centers must follow extracted windows.
 # get_coordinates(center_on_field=True) adds an unused-margin offset without cropping.
 # Crop callers to exact window multiples, making the two conventions identical.
 if a.shape[0]%window or a.shape[1]%window:raise ValueError('Native grids require exact window multiples')
 xy=np.c_[(y+v).ravel(),(x+u).ravel()]
 back=[]
 for arr in [bu,bv]:back.append(RegularGridInterpolator((y[:,0],x[0]),arr,bounds_error=False,fill_value=np.nan)(xy).reshape(x.shape))
 fb=np.hypot(u+back[0],v+back[1]);piv=np.stack([u,v],-1)
 aa=cv2.resize(a,None,fx=downscale,fy=downscale);bb=cv2.resize(b,None,fx=downscale,fy=downscale)
 f=cv2.calcOpticalFlowFarneback(aa,bb,None,.5,4,25,4,7,1.5,0)/downscale
 g=cv2.calcOpticalFlowFarneback(bb,aa,None,.5,4,25,4,7,1.5,0)/downscale
 px=(x*downscale).astype('f4');py=(y*downscale).astype('f4')
 flow=cv2.remap(f,px,py,cv2.INTER_LINEAR)
 gg=cv2.remap(g,(x*downscale+flow[...,0]*downscale).astype('f4'),(y*downscale+flow[...,1]*downscale).astype('f4'),cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT,borderValue=float('nan'))
 fbf=np.linalg.norm(flow+gg,axis=-1)
 std=np.sqrt(np.maximum(uniform_filter(a.astype(float)**2,window)-uniform_filter(a.astype(float),window)**2,0))[y.astype(int),x.astype(int)]
 med=np.stack([median_filter(piv[...,j],3,mode='nearest') for j in range(2)],-1)
 residual=np.linalg.norm(piv-med,axis=-1);norm=residual/(median_filter(residual,3,mode='nearest')+.15)
 return x,y,dict(openpiv=(piv,q,fb),farneback=(flow,np.full(x.shape,np.nan),fbf)),dict(texture_std=std,normalized_median=norm,algorithm_disagreement_px=np.linalg.norm(piv-flow,axis=-1))

def save_product(cfg,name,method,raw,quality,world,pixels,starts,ends,reference=None,roi=None,units='m/s',evidence='B',pairing='S5',attrs=None):
 folder=OUT/'velocity_fields'/name/method;folder.mkdir(parents=True,exist_ok=True)
 raw=np.asarray(raw,dtype='f4');q=np.asarray(quality['snr']);fb=np.asarray(quality['fb']);shape=raw.shape[:-1]
 roi=np.ones(shape[1:],bool) if roi is None else roi
 geom=np.broadcast_to(roi,shape)&np.isfinite(raw).all(-1)
 valid=geom&(fb<2.5)
 if method=='openpiv':valid &= (q>=1.05)&(np.asarray(quality['normalized_median'])<3)
 # Disagreement is observable but is not used to assert which method is correct.
 velocity=np.where(valid[...,None],raw,np.nan)
 ds=xr.Dataset(coords={'time':(starts+ends)/2,'row':np.arange(shape[1]),'col':np.arange(shape[2]),'component':['u','v']})
 dims=('time','row','col','component');sdims=dims[:-1]
 for key,arr in [('velocity',velocity),('raw_velocity',raw)]:ds[key]=(dims,arr)
 for key,arr in [('valid',valid),('geometry_valid',geom),('match_snr',q),('forward_backward_px',fb),('texture_std',quality['texture_std']),('normalized_median',quality['normalized_median']),('algorithm_disagreement_px',quality['algorithm_disagreement_px'])]:ds[key]=(sdims,np.asarray(arr))
 ds['analysis_domain']=(('row','col'),roi);ds['world_x']=(('row','col'),world[...,0]);ds['world_y']=(('row','col'),world[...,1]);ds['pixel_x']=(('row','col'),pixels[...,0]);ds['pixel_y']=(('row','col'),pixels[...,1]);ds['t_start']=('time',starts);ds['t_end']=('time',ends)
 if reference is not None:ds['reference']=(dims,np.asarray(reference,dtype='f4'));ds['reference_valid_mask']=(sdims,np.isfinite(reference).all(-1))
 ds.attrs=dict(version='0.2',sequence=name,method=method,velocity_units=units,coordinate_units='m' if units=='m/s' else 'px',evidence_class='D',reference_class=evidence,pairing_class=pairing,confidence_interval_calibrated=False,water_segmentation_status='analysis_rectangle_not_verified_water_mask',observation_type='direct_visual_estimate',**(attrs or {}))
 ds.to_zarr(folder/'pairs.zarr',mode='w',zarr_format=2)
 # Flat native vectors carry explicit time, source pixel support and quality flags.
 n=world.shape[0]*world.shape[1];flat={'pair_index':np.repeat(np.arange(len(starts)),n),'t_start':np.repeat(starts,n),'t_end':np.repeat(ends,n),'x':np.tile(world[...,0].ravel(),len(starts)),'y':np.tile(world[...,1].ravel(),len(starts)),'u':velocity[...,0].ravel(),'v':velocity[...,1].ravel(),'raw_u':raw[...,0].ravel(),'raw_v':raw[...,1].ravel(),'valid':valid.ravel(),'reference_class':evidence,'pairing_class':pairing,'units':units}
 table(OUT/'native_vectors'/f'{name}_{method}.parquet',pd.DataFrame(flat))
 for length in cfg['windows_s']:
  ag=aggregate(starts,ends,velocity,np.arange(starts[0],ends[-1]-1e-9,length),length,cfg['quality']['production_support_threshold'])
  ad=xr.Dataset(coords={k:v for k,v in ds.coords.items() if k!='time'});ad=ad.assign_coords(time=(ag['t_start']+ag['t_end'])/2)
  for key in ['velocity','support_fraction','valid_duration_s','valid_count']:ad[key]=(dims,ag[key].astype('f4'))
  ad['t_start']=('time',ag['t_start']);ad['t_end']=('time',ag['t_end']);ad['world_x']=ds.world_x;ad['world_y']=ds.world_y;ad.attrs=ds.attrs
  ad.to_zarr(folder/f'window_{length:g}s.zarr',mode='w',zarr_format=2)
 dump(folder/'summary.json',dict(sequence=name,method=method,pairs=len(starts),duration_s=float(ends[-1]-starts[0]),spatial_points=n,valid_fraction=float(valid.sum()/max(np.broadcast_to(roi,valid.shape).sum(),1)),input_signature=signature(cfg),metrics=metrics(raw,reference,valid,roi) if reference is not None else None,attrs=ds.attrs))
 return ds

def _run_stream(cfg,name,frames,window,world_fn,reference_fn=None,roi_fn=None,attrs=None,units='m/s',evidence='B',pairing='S5'):
 """A decoded frame is retained only until the next pair is processed."""
 records={m:dict(raw=[],snr=[],fb=[],texture_std=[],normalized_median=[],algorithm_disagreement_px=[]) for m in ['openpiv','farneback']};starts=[];ends=[];refs=[];previous=None
 for index,t,image in frames:
  if previous is None:previous=(t,image);continue
  pt,a=previous;previous=(t,image)
  x,y,motions,diagnostics=motion_pair(a,image,window,0,.5)
  pixels=np.stack([x,y],-1);world=world_fn(pixels,None);roi=roi_fn(world) if roi_fn else None
  for method,(flow,snr,fb) in motions.items():
   raw=world_fn(pixels,flow)/(t-pt)
   rec=records[method];rec['raw'].append(raw);rec['snr'].append(snr);rec['fb'].append(fb)
   for key,value in diagnostics.items():rec[key].append(value)
  if reference_fn is not None:refs.append(reference_fn(index-1,world))
  starts.append(pt);ends.append(t)
  if index%50==0:print('PRODUCE',name,index,flush=True)
 reference=np.stack(refs) if refs else None
 if hasattr(world_fn,'source_pixels'):source_pixels=world_fn.source_pixels(world)
 elif name.startswith('01'):
  ck,cw,ch,_=camera(name);source_pixels=project(np.c_[world.reshape(-1,2),np.zeros(world.shape[0]*world.shape[1])],ck,cw,ch).reshape(world.shape)
 elif name.startswith('washtreet'):source_pixels=world/.001-1
 else:source_pixels=world.copy()
 for method,rec in records.items():save_product(cfg,name,method,rec.pop('raw'),rec,world,source_pixels,np.asarray(starts),np.asarray(ends),reference,roi,units,evidence,pairing,attrs)

def bodart(cfg,resume=True):
 ref=np.load(V01/'references/bodart_unique.npz');xy=ref['xy'];vel=ref['velocity'];ux=np.unique(xy[:,0]);uy=np.unique(xy[:,1]);order=np.lexsort((xy[:,1],xy[:,0]));fields=vel[:,order].reshape(len(vel),len(ux),len(uy),2)
 for case in cfg['bodart']['orthographic']:
  marker=OUT/'metadata'/(case+'_production.json');key=signature(cfg,[ARTICLE/(case+'.mp4'),Path(__file__)])
  if resume and marker.exists() and json.loads(marker.read_text())['signature']==key:continue
  k,w,h,_=camera(case);x0,x1,y0,y1=cfg['bodart']['expanded_roi'];window=cfg['bodart']['window_px'];corner=project([[x0,y0,0],[x1,y1,0]],k,w,h);left,top=np.maximum(0,np.floor(corner.min(0)).astype(int));right,bottom=np.minimum([w,h],np.ceil(corner.max(0)).astype(int));right=left+(right-left)//window*window;bottom=top+(bottom-top)//window*window
  def frames():
   with av.open(str(ARTICLE/(case+'.mp4'))) as video:
    for i,f in enumerate(video.decode(video=0)):yield i,float(f.pts*f.time_base),f.to_ndarray(format='gray')[top:bottom,left:right]
  def world_fn(p,flow):
   pix=p.reshape(-1,2)+[left,top];base=unproject(pix,k,w,h,0).reshape(p.shape)
   return base if flow is None else unproject(pix+flow.reshape(-1,2),k,w,h,0).reshape(p.shape)-base
  def reference_fn(i,world):return RegularGridInterpolator((ux,uy),fields[i],bounds_error=False,fill_value=np.nan)(world)
  _run_stream(cfg,case+'_expanded',frames(),window,world_fn,reference_fn,lambda a:(a[...,0]>=x0)&(a[...,0]<=x1)&(a[...,1]>=y0)&(a[...,1]<=y1),attrs=dict(source=str((ARTICLE/(case+'.mp4')).relative_to(ROOT)),source_sha256=sha(ARTICLE/(case+'.mp4')),reference_time_convention='field_i_to_pair_i_i_plus_1_assumed_forward_not_author_verified',scale_m_per_pixel=float(1/(w/2*k[0,0])),native_window_px=window,overlap_px=0,not_exact_author_search_area=True),evidence='C',pairing='S2')
  dump(marker,dict(signature=key,status='COMPUTED_CONDITIONAL_REFERENCE_ALIGNMENT'))

def washtreet(cfg,resume=True,tests=None):
 inventory=pd.read_parquet(OUT/'sources/washtreet/frame_inventory.parquet');reports=[]
 for test in (cfg['washtreet']['tests'] if tests is None else tests):
  files=inventory[inventory.test==test].sort_values('member');assert len(files)==1500
  for label,(left,top,width,height) in cfg['washtreet']['rois'].items():
   name=f'washtreet_test{test}_{label}';marker=OUT/'metadata'/(name+'_production.json');key=signature(cfg,[OUT/'sources/washtreet/frame_inventory.parquet',Path(__file__)])
   if resume and marker.exists() and json.loads(marker.read_text())['signature']==key:continue
   def frames():
    for i,p in enumerate(files.path):
     im=tifffile.imread(ROOT/p)
     if im.ndim==3:im=cv2.cvtColor(im,cv2.COLOR_RGB2GRAY)
     yield i,i/25,im[top:top+height,left:left+width]
   def world_fn(p,flow):return (p+[left+1,top+1])*.001 if flow is None else flow*.001
   _run_stream(cfg,name,frames(),cfg['washtreet']['window_px'],world_fn,attrs=dict(source_doi='10.5281/zenodo.3239401',frame_inventory_sha256=sha(OUT/'sources/washtreet/frame_inventory.parquet'),scale_m_per_pixel=.001,geometry_status='AUTHOR_RECTIFICATION_SCALE_INHERITED_RAW_CALIBRATION_NOT_CERTIFIED',coordinate_mapping='author_X=(source_column+1)*0.001;author_Y=(source_row+1)*0.001;global_axis_identity_provisional',source_frames=1500,source_exposure_nominal_s=60,observed_pair_support_s=59.96,native_window_px=64,overlap_px=0,method_difference='single_pass_64_no_overlap_vs_author_two_pass_50percent_overlap'),evidence='B',pairing='S3')
   dump(marker,dict(signature=key,status='COMPUTED_AUTHOR_SCALE_CONDITIONAL_AXES'))
   reports.append(dict(test=test,roi=label,source_frames=1500,pairs=1499,pair_support_s=59.96))
 if reports:table(OUT/'validation/washtreet_sequences.csv',reports)

def compare_washtreet(cfg):
 base=V01/'references/washtreet/5_VelocityResults';xx=np.loadtxt(base/'5.0_X(m).csv',delimiter=';').ravel();yy=np.loadtxt(base/'5.0_Y(m).csv',delimiter=';').ravel();rows=[]
 for test in cfg['washtreet']['tests']:
  files=list(base.glob('*'));vx=next(p for p in files if f'5.{test}_' in p.name and 'vx' in p.name.lower());vy=next(p for p in files if f'5.{test}_' in p.name and 'vy' in p.name.lower())
  values=np.stack([np.loadtxt(vx,delimiter=';').T,np.loadtxt(vy,delimiter=';').T],-1)
  for label in cfg['washtreet']['rois']:
   for method in ['openpiv','farneback']:
    p=OUT/'velocity_fields'/f'washtreet_test{test}_{label}'/method;ds=xr.open_zarr(p/'window_60s.zarr').load();world=np.stack([ds.world_y.values,ds.world_x.values],-1);reference=RegularGridInterpolator((yy,xx),values,bounds_error=False,fill_value=np.nan)(world)
    pred=ds.velocity.values[0];m=metrics(pred,reference);m.update(test=test,roi=label,method=method,pairing_class='S3',reference_class='B',axis_registration_status='PROVISIONAL_SOURCE_GRID_AND_FIGURE_NOT_INDEPENDENT_GEOMETRY',mean_speed_reference=float(np.nanmean(np.linalg.norm(reference,axis=-1))));rows.append(m)
    np.savez_compressed(OUT/'references'/f'washtreet_test{test}_{label}_{method}_mean_reference.npz',reference=reference,prediction=pred,xy=world[...,::-1],valid=np.isfinite(pred).all(-1)&np.isfinite(reference).all(-1))
 table(OUT/'validation/washtreet_author_mean_comparison.csv',rows)

def perspective(cfg,resume=True):
 reports=[]
 for case in cfg['bodart']['perspective']:
  marker=OUT/'metadata'/(case+'_pixel_production.json');key=signature(cfg,[ARTICLE/(case+'.mp4'),Path(__file__)])
  if resume and marker.exists() and json.loads(marker.read_text(encoding='utf8'))['signature']==key:continue
  def frames():
   with av.open(str(ARTICLE/(case+'.mp4'))) as video:
    for i,f in enumerate(video.decode(video=0)):
     image=f.to_ndarray(format='gray')[180:900,320:1600];yield i,float(f.pts*f.time_base),cv2.resize(image,(640,360),interpolation=cv2.INTER_AREA)
  def image_fn(p,flow):return p*2+[320,180] if flow is None else flow*2
  _run_stream(cfg,case+'_pixel_only',frames(),40,image_fn,units='px/s',evidence='C',pairing='S5',attrs=dict(source_sha256=sha(ARTICLE/(case+'.mp4')),geometry_status='NOT_IDENTIFIABLE_WATER_ELEVATION',physical_velocity_certified=False,source_pixel_origin=[320,180],analysis_downscale=.5,native_window_px=80,reference_status='Eulerian_xy_velocity_cannot_be_projected_without_surface_Z',not_exact_author_evaluation=True))
  k,w,h,_=camera(case);p=np.array([[640.,360.],[960.,540.],[1280.,720.]]);sensitivity=[]
  for z in [0,.1,.3,.5]:
   world=unproject(p,k,w,h,z);end=unproject(p+[1,0],k,w,h,z);sensitivity.append(dict(assumed_plane_z_m=z,world_xy=world.tolist(),x_pixel_scale_m=np.linalg.norm(end-world,axis=1).tolist(),status='HYPOTHESIS_ONLY_NOT_PHYSICAL_OBSERVATION'))
  reports.append(dict(case=case,status='PIXEL_TASK_COMPUTED_PHYSICAL_REFERENCE_BLOCKED',elevation_evidence='No water-surface elevation found in source camera/ref files; GCP projection does not establish moving water elevation.',plane_sensitivity=sensitivity));dump(marker,dict(signature=key,status='PIXEL_ONLY'))
 if reports:dump(OUT/'validation/perspective_reference_status.json',reports)
