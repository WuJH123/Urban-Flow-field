"""Actual photometric/track proxies; unknown semantic labels never become all-water truth."""
from .common import *
import cv2,tifffile,xarray as xr,av
from scipy.ndimage import uniform_filter
cv2.setNumThreads(1)

def tracking(a,b,mask=None):
 points=cv2.goodFeaturesToTrack(a,200,.02,5,mask=mask)
 if points is None:return dict(tracks=0,consistent_tracks=0,fb_median_px=None,displacement_median_px=None)
 forward,status,_=cv2.calcOpticalFlowPyrLK(a,b,points,None,winSize=(21,21),maxLevel=3)
 if forward is None:return dict(tracks=0,consistent_tracks=0,fb_median_px=None,displacement_median_px=None)
 backward,st,_=cv2.calcOpticalFlowPyrLK(b,a,forward,None,winSize=(21,21),maxLevel=3);good=(status[:,0]==1)&(st[:,0]==1)&np.isfinite(backward).all((1,2));residual=np.linalg.norm(backward[:,0]-points[:,0],axis=-1);distance=np.linalg.norm(forward[:,0]-points[:,0],axis=-1);good&=np.isfinite(residual)
 return dict(tracks=int(good.sum()),consistent_tracks=int((good&(residual<1)).sum()),fb_median_px=float(np.median(residual[good])) if good.any() else None,displacement_median_px=float(np.median(distance[good])) if good.any() else None)

def run(cfg,resume=True):
 marker=OUT/'metadata/photometric_proxy_production.json';inputs=[OUT/'sources/washtreet/frame_inventory.parquet',Path(__file__)];key=signature(cfg,inputs)
 if resume and marker.exists() and json.loads(marker.read_text(encoding='utf8')).get('signature')==key:return
 inventory=pd.read_parquet(inputs[0]);records=[];folder=OUT/'uncertainty/image_features.zarr';allrecords=[]
 for test in [1,4]:
  files=inventory[inventory.test==test].sort_values('member').path.tolist();buffers={label:dict(brightness=[],blur=[],saturation=[]) for label in cfg['washtreet']['rois']};previous=None
  for i,path in enumerate(files):
   image=tifffile.imread(ROOT/path)
   for label,(left,top,width,height) in cfg['washtreet']['rois'].items():
    a=image[top:top+height,left:left+width];sample=a.astype('f4');x,y=np.meshgrid(np.arange(32,width,64),np.arange(32,height,64));lap=cv2.Laplacian(a,cv2.CV_32F);brightness=uniform_filter(sample,64);blur=np.maximum(uniform_filter(lap*lap,64)-uniform_filter(lap,64)**2,0);saturation=uniform_filter((a>=250).astype('f4'),64)
    for keyname,value in [('brightness',brightness),('blur',blur),('saturation',saturation)]:buffers[label][keyname].append(value[y,x])
    if i%25==1 and previous is not None:
     b=previous[top:top+height,left:left+width];r=tracking(b,a);r.update(test=test,roi=label,source_start_frame=i-1,source_end_frame=i,t_start=(i-1)/25,t_end=i/25,interpretation='image_feature_track_proxy_not_verified_particle_identity');records.append(r)
   previous=image
   if i%250==0:print('PHOTO_FEATURES',test,i,flush=True)
  for label,values in buffers.items():
   dims=('source_frame','row','col');shape=np.asarray(values['brightness']).shape;ds=xr.Dataset(coords={'source_frame':np.arange(len(files)),'row':np.arange(shape[1]),'col':np.arange(shape[2])})
   for variable,keyname in [('local_brightness','brightness'),('laplacian_variance','blur'),('saturated_fraction','saturation')]:ds[variable]=(dims,np.asarray(values[keyname],dtype='f4'))
   ds['time_s']=('source_frame',np.arange(len(files))/25);ds.attrs=dict(source='author_background_processed_TIFF',intensity_is_raw_photometry=False,interpretation='appearance proxies, not calibrated confidence, tracer/reflection identities or physical velocity truth',saturation_rule='processed_uint8>=250, not reflection segmentation',blur_rule='local Laplacian variance over64px support',evidence_class='D');ds.to_zarr(folder,group=f'test{test}_{label}',mode='a',zarr_format=2)
 table(OUT/'uncertainty/image_feature_tracking_consistency.csv',records)
 raw=OUT/'sources/washtreet/raw/NoParticles_30mmh_Cam1 (2).MP4';static=[]
 if raw.exists():
  last=None;next_t=0.
  with av.open(str(raw)) as video:
   for index,frame in enumerate(video.decode(video=0)):
    t=float(frame.pts*frame.time_base)
    if t>5:break
    if t+1e-8<next_t:continue
    a=frame.to_ndarray(format='gray');a=cv2.resize(a,(1920,1080),interpolation=cv2.INTER_AREA);mask=np.zeros(a.shape,dtype='uint8');mask[:75]=255
    if last is not None:
     pt,b=last;r=tracking(b,a,mask);r.update(t_start=pt,t_end=t,source_end_frame=index,pixel_scale_relative_to_raw=.5,static_region='raw image upper150rows, visible curb/wall selected independently of velocity',interpretation='residual static-image motion only; no physical water-speed validation');static.append(r)
    last=(t,a);next_t=t+1
 table(OUT/'uncertainty/static_background_residual_motion.csv',static)
 dump(OUT/'uncertainty/semantic_mask_status.json',dict(encoding={'-1':'unknown/unvalidated','0':'rejected/outside/not_applicable','1':'accepted under explicitly stated scope'},water_segmentation='not independently annotated; native water mask stays unknown',tracer_identity='unverified image-feature candidates; source Test1 seeded but no certified per-particle IDs',reflection_and_occlusion='unknown, not inferred from zeros in background-subtracted frames',static_background='one visible raw curb region tracked; no transfer to author stitched frames without certified mapping',geometry='simulation source camera known; real raw calibration remains failed/conditional',velocity_valid='real physical validity unknown; visual QC is a separate flag',calibrated_confidence=False))
 dump(marker,dict(signature=signature(cfg,inputs),frames=len(inventory),groups=6,track_pairs=len(records),raw_static_pairs=len(static),status='COMPUTED_PROXIES_WITH_EXPLICIT_UNKNOWN_SEMANTIC_LABELS'))

def other_sources(resume=True):
 target=OUT/'uncertainty/bodart_leitao_image_proxies.csv'
 if resume and target.exists():return
 rows=[];corrupt=[]
 videos=[('Bodart',ARTICLE/(name+'.mp4'),None) for name in ['01_particles','01_mesh','02_cloudy','02_sunny']]+[('Leitao',p,2.) for p in sorted((ROOT/'data/raw/leitao').glob('*.avi'))]
 for dataset,path,limit in videos:
  previous=None
  with av.open(str(path)) as video:
   def decoded_frames():
    nonlocal previous
    for packet in video.demux(video.streams.video[0]):
     try:frames=packet.decode()
     except av.error.InvalidDataError as error:
      corrupt.append(dict(source=path.relative_to(ROOT).as_posix(),packet_pts=packet.pts,packet_dts=packet.dts,packet_position=packet.pos,error=str(error)));previous=None;continue
     yield from frames
   for index,frame in enumerate(decoded_frames()):
    t=float(frame.pts*frame.time_base) if frame.pts is not None else None
    if limit is not None and t is not None and t>limit:break
    a=frame.to_ndarray(format='gray');height,width=a.shape;ww=min(512,width);hh=min(512,height);left=(width-ww)//2;top=(height-hh)//2;a=a[top:top+hh,left:left+ww];r=dict(dataset=dataset,source=path.relative_to(ROOT).as_posix(),source_frame=index,frame_index_basis='successful_presentation_decode',frame_pts=frame.pts,time_base=str(frame.time_base),time_s=t,source_pixel_roi=[left,top,ww,hh],brightness_mean=float(a.mean()),texture_std=float(a.std()),laplacian_variance=float(cv2.Laplacian(a,cv2.CV_32F).var()),saturated_fraction=float((a>=250).mean()),mean_abs_temporal_intensity_change=float(np.abs(a.astype(float)-previous.astype(float)).mean()) if previous is not None else None,physical_risk_transfer='UNVALIDATED',semantic_masks='UNKNOWN')
    if index%25==1 and previous is not None:r.update(tracking(previous,a))
    rows.append(r);previous=a
  print('SOURCE_IMAGE_PROBE',dataset,path.name,flush=True)
 table(target,rows)
 dump(OUT/'uncertainty/source_probe_decode_anomalies.json',dict(status='PARTIAL_CORRUPT_PACKETS_SKIPPED_WITH_GAPS' if corrupt else 'PASS',corrupt_packet_count=len(corrupt),records=corrupt,policy='never fabricate/repeat missing frames; reset tracking/intensity continuity after corrupt packets; retain actual same-decode frame PTS'))

def augment_masks(cfg):
 store=OUT/'masks/observability_masks.zarr'
 for p in (OUT/'velocity_fields').glob('*/*/pairs.zarr'):
  ds=xr.open_zarr(p);name=ds.attrs['sequence'];method=ds.attrs['method'];dims=ds.valid.dims;unknown=np.full(ds.valid.shape,-1,dtype='i1');synthetic=name.startswith('01');physical=((ds.calibrated_acceptance.values==1)&ds.valid.values).astype('i1') if synthetic else unknown.copy();geometry=ds.geometry_valid.values.astype('i1') if synthetic else unknown.copy()
  if name.startswith('liege'):geometry=np.where(ds.geometry_valid.values,1 if ds.attrs['geometry_holdout_rmse_px']<=cfg['thresholds']['holdout_reprojection_rmse_px_max'] else 0,0).astype('i1')
  data={n:(dims,unknown.copy()) for n in ['water_mask','static_background_mask','tracer_mask','reflection_mask','occlusion_mask']};data.update(valid_geometry_mask=(dims,geometry),raw_motion_valid_mask=(dims,ds.valid.values.astype('i1')),velocity_valid_mask=(dims,physical),reference_valid_mask=(dims,ds.reference_valid_mask.values.astype('i1') if 'reference_valid_mask' in ds else unknown.copy()),interpolation_mask=(dims,np.zeros(ds.valid.shape,dtype='i1')))
  masks=xr.Dataset(data,coords={k:v for k,v in ds.coords.items() if k!='component'},attrs=dict(encoding='-1 unknown;0 reject/outside/not-interpolated;1 accept under stated scope',water_segmentation_verified=False,raw_motion_valid_mask='visual QC only, not physical water-velocity validity',velocity_valid_mask='simulation development-calibrated acceptance for Case1; real physical validity unknown',valid_geometry_mask='physical-SI geometry, not just numerically defined coordinates',reference_valid_mask='per-pair finite simulation reference; real published mean is not instantaneous truth',interpolation_mask='spatial completion absent in native vectors; reconstruction masks stored separately',evidence_class='D'))
  masks.to_zarr(store,group=name+'/'+method,mode='a',zarr_format=2)
 shape=(2160,3840);static=np.full(shape,-1,dtype='i1');static[:150]=1;np.savez_compressed(OUT/'masks/washtreet_test4_cam1_raw_static_roi.npz',static_background_mask=static,source_shape=shape,source_file='NoParticles_30mmh_Cam1 (2).MP4',classification='visible curb/wall rectangle, not transferred to stitched frames')
 dictionary=OUT/'uncertainty/quality_feature_dictionary.json';features=json.loads(dictionary.read_text(encoding='utf8')) if dictionary.exists() else {};features.update(local_brightness='64px local mean processed-TIFF intensity; not raw reflected radiance',laplacian_variance='64px local variance of image Laplacian; blur proxy, not a calibrated error',saturated_fraction='processed intensity >=250; not reflection classification',feature_tracking_consistency='forward/back Lucas-Kanade residual and accepted count; candidate image features, not certified particle IDs',static_background_residual='actual visible raw curb tracks; analysis pixels are0.5raw pixels; no transfer to stitched image geometry',semantic_mask_unknown='-1 unknown; never silently all-water or valid physical flow');dump(dictionary,features);(OUT/'uncertainty/quality_feature_dictionary.yaml').write_text(yaml.safe_dump(features,allow_unicode=True,sort_keys=False),encoding='utf8')
 data=OUT/'metadata/data_dictionary.json';dictionary=json.loads(data.read_text(encoding='utf8'));dictionary.update(semantic_mask_encoding='-1 unknown,0 rejection/outside,1 scope-qualified acceptance; raw_motion_valid is not physical velocity_valid',semantic_masks=['water_mask','static_background_mask','tracer_mask','reflection_mask','occlusion_mask','valid_geometry_mask','raw_motion_valid_mask','velocity_valid_mask','reference_valid_mask','interpolation_mask'],relative_errors='reference speed <=1e-8 excluded from relative magnitude; direction requires both speeds>1e-8; absolute EPE retains zero-speed references');dump(data,dictionary)

if __name__=='__main__':
 cfg=yaml.safe_load((ROOT/'configs/pilot_v02.yaml').read_text(encoding='utf8'));run(cfg);other_sources()
