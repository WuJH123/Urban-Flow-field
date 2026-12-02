"""Every original decoded frame and interval, with independent source-image anchors."""
from .common import *
import av,cv2,zipfile,re,io,xml.etree.ElementTree as ET
from .image_math import ncc
from .source_vectors import parse

def thumb(a):return cv2.resize(a,(64,64),interpolation=cv2.INTER_AREA)
def rotate(a,k):return np.ascontiguousarray(np.rot90(a,k))
def cosine(a,b):
    a=np.asarray(a,dtype='f4').reshape(len(a),-1);b=np.asarray(b,dtype='f4').reshape(len(b),-1);a-=a.mean(1,keepdims=True);b-=b.mean(1,keepdims=True);a/=np.maximum(np.linalg.norm(a,axis=1,keepdims=True),1e-6);b/=np.maximum(np.linalg.norm(b,axis=1,keepdims=True),1e-6);return 1-a@b.T

def run():
    init();cv2.setNumThreads(1);registry=[];index=[];flags=[];mapping=[];align=[];c=config()['field'];cross=pd.read_csv(ROOT/'configs/city_v11_video_project_crosswalk.csv')
    for record in cross.to_dict('records'):
        project=record['project'];video=OLD/'sources/field'/record['video'];archive=OLD/'sources/field'/(project+'.lspiv.zip');folder=OUT/'cache'/project;folder.mkdir(exist_ok=True)
        with zipfile.ZipFile(archive) as z:
            glob=ET.fromstring(z.read('outputs.dir/global.xml'));names=['img_pgm/'+e.text for e in glob.findall('srcImages/image')];names=[n for n in names if n in z.namelist() and z.getinfo(n).file_size>0];ref=cv2.imdecode(np.frombuffer(z.read(names[0]),np.uint8),0);extract=z.read('outputs.dir/user_extract.dat').decode().replace('\r','').splitlines();extract=[s.strip() for s in extract if s.strip()];declared_start=float(extract[0]);source_thumbs=np.array([thumb(cv2.imdecode(np.frombuffer(z.read(n),np.uint8),0)) for n in names]);source_hash=[hashlib.sha256(z.read(n)).hexdigest() for n in names];source_dt=record['project_dt_s']
            mask=np.zeros(ref.shape,np.uint8)
            try:
                lines=[l.strip() for l in z.read('outputs.dir/stab_areas.dat').decode().replace('\r','').splitlines() if l.strip()];s=lines.index('Zones')+1;num=int(lines[s]);polygon=np.array([[int(v) for v in q.split()] for q in lines[s+1:s+1+num]]);cv2.fillPoly(mask,[polygon],255);mask_basis='published polygon, static interpretation retained as conditional'
            except Exception:mask[:]=255;mask_basis='unknown whole-image feature registration, no verified static support'
        # Rotation selection is image-content based, never selected by speed error.
        with av.open(str(video)) as container:
            stream=container.streams.video[0];container.seek(max(0,int(declared_start/float(stream.time_base))),stream=stream);probe=None
            for f in container.decode(stream):
                if f.pts is not None and float(f.pts*f.time_base)>=declared_start:probe=f.to_ndarray(format='gray');break
        if probe is None:raise ValueError('No frame at declared source crop '+project)
        rotation_cost=[float(cosine([thumb(ref)],[thumb(rotate(probe,k))])[0,0]) for k in range(4)];k=int(np.argmin(rotation_cost));shape=rotate(probe,k).shape;scale=c['analysis_width_px']/shape[1];W=c['analysis_width_px'];H=round(shape[0]*scale);sx=shape[1]/W;sy=shape[0]/H;refsmall=cv2.resize(ref,(W,H));masksmall=cv2.resize(mask,(W,H),interpolation=cv2.INTER_NEAREST);orb=cv2.ORB_create(2000);kp0,de0=orb.detectAndCompute(refsmall,masksmall);gx=np.arange(24,W-24,c['grid_step_px']);gy=np.arange(24,H-24,c['grid_step_px']);xx,yy=np.meshgrid(gx,gy);xy=np.c_[xx.ravel(),yy.ravel()];flow=[];dense=[];cor=[];times=[];thumbnails=[];transforms=[];reg=[];previous=None;last_hash=None;raw_shape=None;starttime=None;old_mean=None
        with av.open(str(video)) as container:
            st=container.streams.video[0];codec=st.codec_context.name;timebase=str(st.time_base);declared_frames=st.frames
            for i,f in enumerate(container.decode(st)):
                raw=f.to_ndarray(format='gray');raw_shape=list(raw.shape);stamp=float(f.pts*f.time_base) if f.pts is not None else np.nan
                if starttime is None:starttime=stamp
                t=stamp-starttime;oriented=rotate(raw,k);small=cv2.resize(oriented,(W,H),interpolation=cv2.INTER_AREA);h=hashlib.sha256(raw.tobytes()).hexdigest();thumbnails.append(thumb(oriented));times.append(t);kp,de=orb.detectAndCompute(small,None);M=np.full((3,3),np.nan);count=0;res=np.nan;area=None
                if de is not None and de0 is not None:
                    matches=cv2.BFMatcher(cv2.NORM_HAMMING).knnMatch(de,de0,k=2);good=[a for q in matches if len(q)==2 for a,b in [q] if a.distance<.75*b.distance]
                    if len(good)>=8:
                        p=np.float32([kp[a.queryIdx].pt for a in good]);q=np.float32([kp0[a.trainIdx].pt for a in good]);m,ok=cv2.findHomography(p,q,cv2.RANSAC,2.)
                        if m is not None and ok is not None:
                            inliers=ok.ravel().astype(bool);count=int(inliers.sum())
                            if count>=8:M=m;res=float(np.median(np.linalg.norm(cv2.perspectiveTransform(p[None],m)[0][inliers]-q[inliers],axis=-1)));area=float(cv2.contourArea(cv2.convexHull(p[inliers]))/(W*H))
                transforms.append(M);reg.append(dict(project_id=project,frame_id=i,timestamp_relative_s=t,inliers=count,background_residual_analysis_px=res,feature_area_fraction=area,static_support=mask_basis,registration='source-image projective matching, not 3D pose'))
                duplicate=h==last_hash;blur=float(cv2.Laplacian(small,cv2.CV_32F).var());brightness=float(small.mean());flags.append(dict(video_id=project,frame_id=i,duplicate_content=duplicate,blur_laplacian_variance=blur,mean_brightness=brightness,brightness_change=brightness-old_mean if old_mean is not None else None,material_type='UNKNOWN_NOT_AUTOMATIC_WATER_TRUTH',camera_registration_inliers=count))
                index.append(dict(video_id=project,frame_id=i,decoder_output_order=i,display_order=i,coded_picture_order=None,pts=f.pts,dts=f.dts,time_base=timebase,original_video_pts_s=stamp,timestamp_relative_s=t,pict_type=str(f.pict_type),raw_height=raw.shape[0],raw_width=raw.shape[1],pixel_frame_sha256=h,source_id='EITAMZ_V1',nominal_filename_clock=record['filename_clock'],timestamp_utc=None,clock_uncertainty_s=None))
                if previous is not None:
                    ff=cv2.calcOpticalFlowFarneback(previous,small,None,.5,3,15,3,5,1.2,0);d=ff[xy[:,1].astype(int),xy[:,0].astype(int)];n,cc=ncc(previous,small,xy,c['ncc_ia_px'],c['ncc_radius_px']);flow.append(n*np.array([sx,sy]));dense.append(d*np.array([sx,sy]));cor.append(cc)
                previous=small;last_hash=h;old_mean=brightness
                if i%300==0:print('FULL_VIDEO',project,i,flush=True)
        times=np.array(times);valid_time=np.isfinite(times[:-1])&np.isfinite(times[1:])&(np.diff(times)>0);flow=np.asarray(flow,dtype='f4');dense=np.asarray(dense,dtype='f4');flow[~valid_time]=np.nan;dense[~valid_time]=np.nan
        np.savez_compressed(folder/'full_native_motion.npz',ncc_displacement_px=flow,farneback_displacement_px=dense,correlation=np.asarray(cor,dtype='f4'),grid_xy=xy*np.array([sx,sy]),times=times,time_valid=valid_time,frame_to_source_analysis_H=transforms,analysis_to_oriented_scale=np.array([sx,sy]),orientation_rot90=k,original_raw_shape=raw_shape,oriented_shape=shape,source_image_shape=ref.shape)
        np.savez_compressed(folder/'frame_fingerprints.npz',thumbnails=np.array(thumbnails),times=times)
        distance=cosine(source_thumbs,np.array(thumbnails));starts=np.arange(max(0,len(times)-len(names)+1));cost=np.array([distance[np.arange(len(names)),s+np.arange(len(names))].mean() for s in starts]);order=np.argsort(cost);best=int(order[0]);second=float(cost[order[1]]) if len(order)>1 else None;relative_gap=(second-float(cost[best]))/max(second,1e-9) if second is not None else None;first_number=int(re.search(r'(\d+)\.png',names[0]).group(1));prior=declared_start+(first_number-1)*source_dt;consistent=abs(times[best]-prior)<=max(.15,3*np.nanmedian(np.diff(times)));anchored=bool(consistent and relative_gap is not None and relative_gap>=.05);status='CONTENT_SEQUENCE_AND_EXTRACTION_CONSISTENT' if anchored else 'AMBIGUOUS_OR_UNANCHORED';alignment=dict(project_id=project,status=status,rotation_quarterturns=k,rotation_costs=rotation_cost,source_images=len(names),candidate_first_video_frame=best,candidate_first_time_s=float(times[best]),declared_source_cut_start_s=declared_start,declared_expected_first_image_s=prior,sequence_mean_cosine_distance=float(cost[best]),runner_up_distance=second,relative_sequence_gap=relative_gap,unique_match_qualified=anchored,criterion='fixed .05 sequence margin and source cut prior within max(.15s,3 frame intervals); association rule, not physical accuracy gate',source_private_path_not_saved=True)
        align.append(alignment)
        for j,name in enumerate(names):mapping.append(dict(project_id=project,source_member=name,source_member_sha256=source_hash[j],source_image_index=j,video_frame_id=best+j if anchored else None,candidate_frame_id=best+j,video_pts_s=float(times[best+j]) if anchored else None,project_relative_time_s=j*source_dt,match_cosine_distance=float(distance[j,best+j]),status=status,orientation_rot90=k))
        registry.append(dict(video_id=project,filename=video.name,source_doi='10.57745/EITAMZ',source_version='1.0',source_sha256=sha(video),codec=codec,time_base=timebase,declared_frames=declared_frames,decoded_frames=len(times),raw_height=raw_shape[0],raw_width=raw_shape[1],duration_s=float(times[-1]),possible_pairs=len(times)-1,time_valid_pairs=int(valid_time.sum()),motion_processed_pairs=len(flow),time_invalid_pairs=int((~valid_time).sum()),actual_time_support_s=float(np.diff(times)[valid_time].sum()),source_alignment=status,nominal_filename_clock=record['filename_clock'],utc='UNKNOWN',license='Etalab-2.0',motion_coordinate_system='original oriented source frame pixels; rot90 transform stored',analysis_resampling='480px width; displacement restored to oriented original pixel units'))
        table(OUT/'validation'/(project+'_registration.csv'),reg);print('VIDEO_COMPLETE',project,len(times),'source anchor',status,'gap',relative_gap,flush=True)
    table(OUT/'field/full_video_registry.csv',registry);table(OUT/'field/full_frame_index.parquet',index);table(OUT/'field/source_image_to_video_frame.parquet',mapping);table(OUT/'quality/video_quality_flags.parquet',flags);dump(OUT/'field/source_crop_alignment_report.json',dict(projects=align,absolute_clock_not_inferred=True));dump(OUT/'validation/full_video_production_report.json',dict(videos=len(registry),decoded_frames=sum(r['decoded_frames'] for r in registry),processed_pairs=sum(r['motion_processed_pairs'] for r in registry),actual_support_s=sum(r['actual_time_support_s'] for r in registry),classification='all full-video pixel motion, not all are physical water speed',source_anchors=sum(r['unique_match_qualified'] for r in align)))
if __name__=='__main__':run()
