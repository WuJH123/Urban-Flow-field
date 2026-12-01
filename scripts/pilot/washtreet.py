from .pipeline import *
from .remotezip import member,catalog
import concurrent.futures,zlib

def acquire_washtreet(cfg):
    record=json.loads((OUT/'metadata/washtreet_record.json').read_text());selected=[]
    processed=json.loads((OUT/'metadata/washtreet_processed_zip_members.json').read_text())
    for testid in cfg['washtreet']['selected_test_ids']:
        prefix=f'/4.{testid}_';members=[f for f in processed if prefix in f['name'] and f['name'].lower().endswith('.tif')][:cfg['washtreet']['processed_frames_per_case']]
        for f in members:selected.append(('4_ProcessedFrames_SteadyFlow.zip',f,OUT/'references/washtreet/frames'/f'test{testid}'/Path(f['name']).name))
    calibration=json.loads((OUT/'metadata/3_SpatialCalibration.zip.members.json').read_text())
    for f in calibration:
        if 'Reference_points' in f['name'] or ('3.3_' in f['name'] and 'Cam2' in f['name']):selected.append(('3_SpatialCalibration.zip',f,OUT/'calibration/washtreet'/Path(f['name']).name))
    raw=json.loads((OUT/'metadata/2.3_RawVideos_Particles_80mmh.zip.members.json').read_text())
    f=next(f for f in raw if 'Cam2_Calibration' in f['name'])
    selected.append(('2.3_RawVideos_Particles_80mmh.zip',f,OUT/'references/washtreet/raw'/Path(f['name']).name))
    def get(item):
        archive,f,target=item
        if f['bytes']>cfg['washtreet']['max_selected_member_bytes']:raise ValueError('Selected member exceeds frozen limit')
        url='https://zenodo.org/records/3239401/files/'+archive+'?download=1';member(url,f,target)
        return dict(archive=archive,member=f['name'],local=target.relative_to(ROOT).as_posix(),bytes=f['bytes'],crc32=f['crc32'],sha256=sha256(target),transport='HTTP exact range + ZIP member CRC',source_archive_md5=next(x['checksum'] for x in record['files'] if x['key']==archive))
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:result=list(ex.map(get,selected))
    dump(OUT/'references/washtreet/selected_sources.json',dict(record='https://doi.org/10.5281/zenodo.3239401',archive_md5_verified=False,member_crc_and_sha256_verified=True,total_selected_bytes=sum(x['bytes'] for x in result),files=result))
    print('WASHTREET_ACQUIRED',len(result),flush=True)

def process_washtreet(cfg):
    reports=[]
    for test in cfg['washtreet']['selected_test_ids']:
        paths=sorted((OUT/'references/washtreet/frames'/f'test{test}').glob('*.tif'))
        if len(paths)<2:raise RuntimeError('WASHTREET frames not acquired')
        images=[cv2.imdecode(np.fromfile(p,np.uint8),cv2.IMREAD_GRAYSCALE) for p in paths]
        if any(i is None for i in images):raise RuntimeError('TIFF read failure')
        h,w=images[0].shape
        # A fixed central local patch, selected before seeing velocity errors.
        left=w//2-384;top=h//2-256;a0=images[0]
        cv2.imencode('.png',cv2.resize(a0,(min(w,1500),round(h*min(w,1500)/w))))[1].tofile(OUT/'masks'/f'washtreet_test{test}_full_preview.png')
        series=[im[top:top+512,left:left+768] for im in images]
        metrics=[]
        for method in ['openpiv','farneback']:
            vs=[];qs=[];ms=[];dp=[]
            for i,(a,b) in enumerate(zip(series[:-1],series[1:])):
                x,y,u,v,q=motion(a,b,method,64,32)
                valid=np.isfinite(u)&np.isfinite(v)
                if method=='openpiv':valid &= q>=cfg['bodart']['signal_to_noise_min']
                # Conventional local plot coordinates: horizontal column, vertical image-up.
                value=np.stack([u,-v],-1)*.001*25
                vs.append(np.where(valid[...,None],value,np.nan));qs.append(q);ms.append(valid);dp.append(np.stack([u,v],-1))
            vel=np.stack(vs);quality=np.stack(qs);valid=np.stack(ms);displacement=np.stack(dp);shape=vel.shape
            folder=OUT/'velocity_fields'/f'washtreet_test{test}'/method;folder.mkdir(parents=True,exist_ok=True)
            coords=dict(time=(np.arange(len(vs))+.5)/25,row=np.arange(shape[1]),col=np.arange(shape[2]),component=['u','v'])
            attrs=dict(source='WASHTREET author orthorectified and background-filtered images',velocity_units='m/s',scale_m_per_pixel=.001,frame_dt_s=.04,time_status='author-documented 25fps extracted sequence, no per-image acquisition PTS',geometry_status='source-rectified relative local plane, image-to-author-global-origin pending',water_roi='fixed central patch, manual verification pending',source_experiment=test,reference_class='published_visual_mean_not_independent_sensor',candidate_only=True,source_frames=len(images),raw_calibration_clip='test3 geometry audit only; not the same dynamic experiment')
            ds=xr.Dataset({'velocity':(('time','row','col','component'),vel.astype('f4')),'displacement_px':(('time','row','col','component'),displacement.astype('f4')),'valid':(('time','row','col'),valid),'match_snr':(('time','row','col'),quality),'local_x_m':(('row','col'),(x+left)*.001),'local_y_m':(('row','col'),-(y+top)*.001),'t_start':('time',np.arange(len(vs))/25),'t_end':('time',(np.arange(len(vs))+1)/25)},coords=coords,attrs=attrs)
            ds.to_zarr(folder/'pairs.zarr',mode='w',zarr_format=2)
            for length in cfg['aggregation_windows_s']:
                starts=np.arange(0,len(vs)/25-1e-9,length);ag=[];cov=[]
                for t in starts:
                    result,support=interval_mean(ds.t_start.values,ds.t_end.values,vel,t,min(t+length,len(vs)/25));ag.append(result);cov.append(support)
                xr.Dataset({'velocity':(('time','row','col','component'),np.stack(ag)),'time_coverage':(('time','row','col','component'),np.stack(cov))},coords={**{k:v for k,v in coords.items() if k!='time'},'time':starts},attrs=attrs).to_zarr(folder/f'velocity_{str(length).replace(".","p")}s.zarr',mode='w',zarr_format=2)
            n=shape[1]*shape[2]
            save_table(Path('native_vectors')/f'washtreet_test{test}_{method}.parquet',dict(frame_start=np.repeat(np.arange(len(vs)),n),frame_end=np.repeat(np.arange(1,len(vs)+1),n),t_start=np.repeat(np.arange(len(vs))/25,n),t_end=np.repeat(np.arange(1,len(vs)+1)/25,n),local_x_m=np.tile((x.ravel()+left)*.001,len(vs)),local_y_m=np.tile(-(y.ravel()+top)*.001,len(vs)),u_m_s=vel[...,0].ravel(),v_m_s=vel[...,1].ravel(),valid=valid.ravel(),match_snr=quality.ravel(),observation_type='direct_visual_estimate_from_published_processed_images'))
            metrics.append(dict(method=method,valid_fraction=float(valid.mean()),median_speed_m_s=float(np.nanmedian(np.linalg.norm(vel,axis=-1))),temporally_variable_nodes=int(np.sum(np.nanstd(vel,axis=0).max(-1)>1e-6)),pairs=len(vs)))
        reports.append(dict(test=test,image_shape=[h,w],sample_frames=len(images),start_frame=paths[0].name,end_frame=paths[-1].name,local_patch_pixels=[left,top,768,512],duration_s=(len(images)-1)/25,results=metrics,scientific_status='CANDIDATE; independent physical validation and global registration BLOCKED',author_documentation='1_TestsDescription.pdf section 3: 1500 continuous frames/60s,1 pixel=1mm',not_simultaneous_with_other_tests=True))
    dump(OUT/'validation/washtreet_report.json',dict(status='GO_CONDITIONAL',experiments=reports,novel_product='pairwise and 0.5/1/2s local candidate fields instead of only published 60s mean',limitations=['short subset cannot validate 60s stationary mean','processed images have author background subtraction','water mask requires independent human review','raw calibration clip is a different experiment, cannot imply full raw-to-dynamic validation']))

def raw_geometry_audit(cfg):
    from .io import decode_frames
    stillpath=OUT/'calibration/washtreet/3.3_Particles_80mmh_Cam2.tif'
    rawpath=next((OUT/'references/washtreet/raw').glob('*.MP4'))
    still=cv2.imdecode(np.fromfile(stillpath,np.uint8),cv2.IMREAD_COLOR)
    # Explicit analyst seeds on the source photo; source survey IDs inferred from
    # the visible regular grid. This is a candidate annotation pending review.
    seeds=[(1,81,288),(2,357,275),(3,630,263),(4,901,252),(5,1171,238),
           (12,131,444),(13,399,433),(14,638,422),(15,875,411),(16,1117,399),
           (23,190,575),(24,413,554),(25,635,543),(26,855,532),(27,1078,519),
           (35,228,686),(36,447,661),(37,652,647),(38,858,633),(39,1060,615)]
    b,g,r=cv2.split(still.astype('f4'));score=r-(g+b)/2
    score=score-cv2.GaussianBlur(score,(0,0),9)
    survey=pd.read_csv(OUT/'calibration/washtreet/3.0_Reference_points.csv',sep=';').set_index('Reference_point')
    pixels=[];world=[];ids=[]
    for pid,xx,yy in seeds:
        x=int(xx*still.shape[1]/1280);y=int(yy*still.shape[0]/720);radius=45
        cut=score[max(0,y-radius):y+radius+1,max(0,x-radius):x+radius+1]
        yy0,xx0=np.indices(cut.shape);weights=np.maximum(cut-np.percentile(cut,97),0)
        if weights.sum()<=0:continue
        cx=float((xx0*weights).sum()/weights.sum()+max(0,x-radius));cy=float((yy0*weights).sum()/weights.sum()+max(0,y-radius))
        pixels.append([cx,cy]);world.append(survey.loc['RP'+str(pid),['X(mm)','Y(mm)']].to_numpy(float)/1000);ids.append(pid)
    pixels=np.array(pixels);world=np.array(world);held=np.arange(len(ids))%4==0
    H,_=cv2.findHomography(pixels[~held],world[~held],0)
    projected=cv2.perspectiveTransform(world[None].astype('f8'),np.linalg.inv(H))[0];errors=np.linalg.norm(projected-pixels,axis=1)
    save_table(Path('calibration/washtreet/candidate_survey_control_points.csv'),dict(point_id=ids,pixel_col=pixels[:,0],pixel_row=pixels[:,1],world_X_m=world[:,0],world_Y_m=world[:,1],heldout=held,reprojection_error_px=errors,annotation_status='analyst_grid_index_inference_pending_independent_review'))
    # Original video frame and PTS from one actual decode, not the source photo.
    rec,frame=next(decode_frames(rawpath));cv2.imencode('.png',cv2.resize(frame,(1280,720)))[1].tofile(OUT/'calibration/washtreet/raw_clip_preview.png')
    small1=cv2.cvtColor(still,cv2.COLOR_BGR2GRAY);sift=cv2.SIFT_create(nfeatures=7000)
    k1,d1=sift.detectAndCompute(small1,None);k2,d2=sift.detectAndCompute(frame,None)
    matcher=cv2.BFMatcher();pairs=matcher.knnMatch(d1,d2,k=2);good=[a for a,b in pairs if a.distance<.7*b.distance]
    src=np.float32([k1[m.queryIdx].pt for m in good]);dst=np.float32([k2[m.trainIdx].pt for m in good]);test=np.arange(len(good))%5==0
    T,mask=cv2.findHomography(src[~test],dst[~test],cv2.RANSAC,3.)
    residual=np.linalg.norm(cv2.perspectiveTransform(src[test][None],T)[0]-dst[test],axis=1)
    dump(OUT/'calibration/washtreet/raw_geometry_audit.json',dict(status='CANDIDATE_NOT_INDEPENDENTLY_REVIEWED',source_still=stillpath.relative_to(ROOT),source_raw_clip=rawpath.relative_to(ROOT),raw_frame=rec,source_scale='survey coordinates in mm converted to m; never fit to velocity',survey_control_count=len(ids),heldout_control_count=int(held.sum()),heldout_reprojection_rmse_px=float(np.sqrt(np.mean(errors[held]**2))),homography_photo_pixels_to_world_m=H,source_photo_to_video_homography=T,feature_matches=len(good),feature_holdout_median_px=float(np.median(residual)),note='raw test3 calibration clip is not dynamic test1/test4; this does not certify their raw-to-field chain or water height'))
    print('WASHTREET_RAW_GEOMETRY',len(ids),float(np.sqrt(np.mean(errors[held]**2))),flush=True)
