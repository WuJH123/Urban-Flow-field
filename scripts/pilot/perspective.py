from .pipeline import *
import shutil

def enforce_pixel_only(cfg):
    # Assumed-plane outputs are sensitivity diagnostics, never observations.
    source=OUT/'velocity_fields/02_cloudy';target=OUT/'diagnostics/perspective_plane_z0/02_cloudy'
    if source.exists():
        assert source.resolve().is_relative_to((OUT/'velocity_fields').resolve())
        assert target.resolve().is_relative_to((OUT/'diagnostics').resolve())
        target.parent.mkdir(parents=True,exist_ok=True)
        if target.exists():
            for path in source.rglob('*'):
                relative=path.relative_to(source);destination=target/relative
                if path.is_dir():destination.mkdir(parents=True,exist_ok=True)
                else:destination.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(path,destination)
        else:shutil.move(str(source),str(target))
        # Remove only this newly generated legacy candidate directory after a
        # successful verified copy; original acquisition data are never touched.
        if source.exists():
            assert source.resolve().is_relative_to((OUT/'velocity_fields').resolve())
            for p in source.rglob('*'):
                if p.is_file():assert sha256(p)==sha256(target/p.relative_to(source))
            shutil.rmtree(source)
    for store in target.rglob('*.zarr'):
        ds=xr.open_zarr(store).load();ds.close()
        ds.attrs['scientific_observation']=False
        ds.attrs['data_role']='assumed_plane_sensitivity_not_observation'
        ds.to_zarr(store,mode='w',zarr_format=2)
    native=OUT/'native_vectors'
    for p in native.glob('02_cloudy_*.parquet'):
        if 'pixel_motion' in p.name:continue
        destination=OUT/'diagnostics/perspective_plane_z0/native_vectors'/p.name
        destination.parent.mkdir(parents=True,exist_ok=True);shutil.move(str(p),str(destination))
    path=ARTICLE/'02_cloudy.mp4';frames=[];records=[]
    # This pixel ROI is visibly water in the source image, no assumed world plane.
    left,top,width,height=640,600,384,256
    for r,image in decode_frames(path):records.append(r);frames.append(image[top:top+height,left:left+width])
    times=np.array([r['time_s'] for r in records]);ids=np.arange(0,200,2)
    for method in ['openpiv','farneback']:
        velocities=[];valids=[];qs=[];displacements=[]
        for i in ids:
            x,y,u,v,q=motion(frames[i],frames[i+2],method,48,24)
            valid=np.isfinite(u)&np.isfinite(v)
            if method=='openpiv':valid &= q>=cfg['bodart']['signal_to_noise_min']
            dp=np.stack([u,v],-1);velocities.append(np.where(valid[...,None],dp/(times[i+2]-times[i]),np.nan));valids.append(valid);qs.append(q);displacements.append(dp)
        vel=np.stack(velocities);valid=np.stack(valids);dp=np.stack(displacements);quality=np.stack(qs)
        attrs=dict(source='02_cloudy.mp4 native image pixels',velocity_units='px/s',physical_scale_available=False,metric_status='NOT_IDENTIFIABLE_PIXEL_MOTION_ONLY',water_elevation_status='NOT_IDENTIFIABLE',method=method,water_roi_status='candidate source-image rectangle, not plane-derived',assumed_plane_products='diagnostics/perspective_plane_z0 only, not observations')
        ds=xr.Dataset({'velocity':(('time','row','col','component'),vel.astype('f4')),'displacement_px':(('time','row','col','component'),dp.astype('f4')),'valid':(('time','row','col'),valid),'match_snr':(('time','row','col'),quality),'pixel_x':(('row','col'),x+left),'pixel_y':(('row','col'),y+top),'t_start':('time',times[ids]),'t_end':('time',times[ids+2])},coords=dict(time=(times[ids]+times[ids+2])/2,row=np.arange(x.shape[0]),col=np.arange(x.shape[1]),component=['column','row']),attrs=attrs)
        folder=OUT/'velocity_fields/02_cloudy_pixel_motion'/method;folder.mkdir(parents=True,exist_ok=True);ds.to_zarr(folder/'pairs.zarr',mode='w',zarr_format=2)
        n=x.size
        save_table(Path('native_vectors')/('02_cloudy_'+method+'_pixel_motion.parquet'),dict(frame_start=np.repeat(ids,n),frame_end=np.repeat(ids+2,n),t_start=np.repeat(times[ids],n),t_end=np.repeat(times[ids+2],n),pixel_x=np.tile((x+left).ravel(),len(ids)),pixel_y=np.tile((y+top).ravel(),len(ids)),dx_px=dp[...,0].ravel(),dy_px=dp[...,1].ravel(),column_px_per_s=vel[...,0].ravel(),row_px_per_s=vel[...,1].ravel(),valid=valid.ravel(),metric_units_available=False))
    dump(OUT/'validation/perspective_policy.json',dict(status='BLOCKED',physical_velocity_published_as_observation=False,source_pixel_motion_produced=True,scenario_location='diagnostics/perspective_plane_z0',reason='water elevation unresolved; source camera matrix alone does not define physical surface displacement',source_pixel_roi=[left,top,width,height]))
