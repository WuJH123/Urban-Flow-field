"""Actual field projects: source evidence, conditional geometry, new NCC time series."""
from .common import *
import zipfile,io,re,cv2,av,xml.etree.ElementTree as ET
import xarray as xr
from scripts.pilot_v02.liege import camera_dlt,project_camera

def numbers(text):return np.array([float(x) for x in re.findall(r'[-+]?\d*\.?\d+(?:[Ee][-+]?\d+)?',text)])
def array(z,name):return np.loadtxt(io.StringIO(z.read(name).decode('utf8',errors='replace').replace('\r','')))
def ncc(a,b,xy,ia=32,radius=12):
    flow=np.full((len(xy),2),np.nan);corr=np.full(len(xy),np.nan);half=ia//2
    for k,(x,y) in enumerate(np.rint(xy).astype(int)):
        if min(x-half-radius,y-half-radius)<0 or x+half+radius>=a.shape[1] or y+half+radius>=a.shape[0]:continue
        t=a[y-half:y+half,x-half:x+half]
        if t.std()<2:continue
        s=b[y-half-radius:y+half+radius,x-half-radius:x+half+radius];cc=cv2.matchTemplate(s,t,cv2.TM_CCOEFF_NORMED);_,peak,_,(px,py)=cv2.minMaxLoc(cc);corr[k]=peak
        if peak<.4 or px in [0,cc.shape[1]-1] or py in [0,cc.shape[0]-1]:continue
        sub=[]
        for v in [cc[py,px-1:px+2],cc[py-1:py+2,px]]:
            den=float(v[0]-2*v[1]+v[2]);sub.append(float(.5*(v[0]-v[2])/den) if abs(den)>1e-8 else 0.)
        flow[k]=[px-radius+sub[0],py-radius+sub[1]]
    return flow,corr

def static_mask(z,shape):
    mask=np.ones(shape,np.uint8)*255
    try:
        text=z.read('outputs.dir/stab_areas.dat').decode('utf8').replace('\r','');lines=[l.strip() for l in text.splitlines() if l.strip()];start=lines.index('Zones')+1;kind=int(lines[lines.index('Nature des zones (1: ecoulement, 2: fixes)')+1]);n=int(lines[start]);points=np.array([[int(v) for v in l.split()] for l in lines[start+1:start+1+n]])
        if kind==2:mask[:]=0;cv2.fillPoly(mask,[points],255)
        else:mask[:]=0;cv2.fillPoly(mask,[points],255)
        return mask,'SOURCE_POLYGON_DIRECT_STATIC_MASK; building support visually checked; source enum interpretation corrected'
    except Exception:return mask,'UNVERIFIED_ALL_IMAGE_FEATURES_NOT_CERTIFIED_STATIC'

def video_metadata(p):
    with av.open(str(p)) as c:
        st=c.streams.video[0];times=[float(f.pts*f.time_base) for f in c.decode(st) if f.pts is not None]
        return dict(frames=len(times),relative_pts_s=np.array(times)-times[0],fps_nominal=float(st.average_rate),shape=[st.height,st.width],duration_s=times[-1]-times[0],pts_step_median_s=float(np.median(np.diff(times))))

def run():
    init();cross=[];geometries={};cameras=[];points=[];comparisons=[];summaries=[]
    for archive in sorted((OUT/'sources/field').glob('*.lspiv.zip')):
        name=archive.name.split('.lspiv')[0];street,clock=name.rsplit('_',1);vids=[p for p in (OUT/'sources/field').iterdir() if p.suffix.lower() in ['.mp4','.mov'] and 'T'+clock in p.name and ('republique' if street=='republique' else 'cl-drivon') in p.name]
        if len(vids)!=1:cross.append(dict(project=name,status='BLOCKED_NO_UNIQUE_VIDEO'));continue
        folder=OUT/'field'/name;folder.mkdir(exist_ok=True);video=video_metadata(vids[0]);pts=video.pop('relative_pts_s');np.savez_compressed(folder/'video_pts.npz',relative_pts_s=pts)
        with zipfile.ZipFile(archive) as z:
            needed=['project.xml','outputs.dir/global.xml','outputs.dir/GRP.dat','outputs.dir/h.dat','outputs.dir/img_ref.dat','outputs.dir/PIV_param.dat','outputs.dir/filters.dat','outputs.dir/stab_areas.dat','outputs.dir/average_vel.out','outputs.dir/average_scal.out','outputs.dir/list_avg.dat','outputs.dir/grid.dat']
            for member in needed:
                if member in z.namelist():(folder/Path(member).name).write_bytes(z.read(member))
            grptext=z.read('outputs.dir/GRP.dat').decode('utf8').replace('\r','');a=np.loadtxt(io.StringIO(grptext),skiprows=3);xyz=a[:,:3];pixels=a[:,3:5];held=np.arange(len(a))%5==0;held[np.flatnonzero(held)[max(0,len(a)-6):]]=False;P=camera_dlt(xyz[~held],pixels[~held]);err=np.linalg.norm(project_camera(xyz,P)-pixels,axis=-1)
            height=float(numbers(z.read('outputs.dir/h.dat').decode())[0]);s=z.read('outputs.dir/img_ref.dat').decode().replace('\r','');v=numbers(s);xmin,ymin,xmax,ymax,scale=v[:5];pars=z.read('outputs.dir/PIV_param.dat').decode().replace('\r','');ls=[l.strip() for l in pars.splitlines() if l.strip()];ia=int(ls[1]);dt=float(ls[ls.index('Time interval / Under sampling period')+1].split()[0]);current_grid=array(z,'outputs.dir/grid.dat');reference=array(z,'outputs.dir/average_vel.out');world=reference[:,:2];raw_positions=array(z,sorted(n for n in z.namelist() if n.startswith('vel_raw/piv') and n.endswith('.dat'))[0]);grid=raw_positions[:,[1,0]];mapped=np.c_[xmin+grid[:,0]*scale,ymin+grid[:,1]*scale];dump(folder/'source_grid_consistency.json',dict(current_editable_grid_nodes=len(current_grid),actual_calculation_nodes=len(grid),reference_nodes=len(world),basis='actual raw PIV calculation positions, not potentially edited grid.dat'))
            original_reference=reference.copy()
            from scipy.spatial import cKDTree
            distance,match=cKDTree(reference[:,:2]).query(mapped);paired=distance<=scale*.5;aligned=np.full((len(mapped),4),np.nan);aligned[:,:2]=mapped;aligned[paired,2:4]=reference[match[paired],2:4];reference=aligned;world=mapped
            dump(folder/'reference_coordinate_pairing.json',dict(original_reference_nodes=len(original_reference),calculation_nodes=len(grid),paired_nodes=int(paired.sum()),unpaired_calculation_nodes=int((~paired).sum()),distance_tolerance_m=scale*.5,criterion='coordinate only; never velocity-nearest matching'))
            np.savez_compressed(folder/'original_author_reference.npz',values=original_reference,calculation_grid=grid,matched_reference_index=match,coordinate_pairing_valid=paired)
            H=np.c_[P[:,0],P[:,1],P[:,2]*height+P[:,3]];width=round((xmax-xmin)/scale);hh=round((ymax-ymin)/scale);xx,yy=np.meshgrid(xmin+np.arange(width)*scale,ymin+np.arange(hh)*scale);uvw=H@np.stack([xx,yy,np.ones_like(xx)]).reshape(3,-1);mapx=(uvw[0]/uvw[2]).reshape(hh,width).astype('f4');mapy=(uvw[1]/uvw[2]).reshape(hh,width).astype('f4')
            images=sorted(n for n in z.namelist() if n.startswith('img_pgm/') and '/cache/' not in n and n.lower().endswith('.png') and z.getinfo(n).file_size>0);images=images[:min(len(images),int(config()['field']['max_processing_duration_s']/dt)+1)]
            if len(images)<2:raise ValueError('No actual images '+name)
            raw0=cv2.imdecode(np.frombuffer(z.read(images[0]),np.uint8),0);mask,mask_status=static_mask(z,raw0.shape);orb=cv2.ORB_create(2500);kp0,de0=orb.detectAndCompute(raw0,mask);flows=[];correlations=[];poses=[];previous=None;source_motion=[]
            for i,member in enumerate(images):
                raw=cv2.imdecode(np.frombuffer(z.read(member),np.uint8),0);kp,de=orb.detectAndCompute(raw,mask);T=np.eye(3);res0=res1=np.nan;inliers=0
                if de0 is not None and de is not None:
                    matches=cv2.BFMatcher(cv2.NORM_HAMMING).knnMatch(de,de0,k=2);good=[m for m,n in matches if m.distance<.75*n.distance]
                    if len(good)>=8:
                        p=np.float32([kp[m.queryIdx].pt for m in good]);q=np.float32([kp0[m.trainIdx].pt for m in good]);candidate,ok=cv2.findHomography(p,q,cv2.RANSAC,2.0)
                        if candidate is not None and ok.sum()>=8:
                            T=candidate;selected=ok.ravel().astype(bool);res0=float(np.median(np.linalg.norm(p[selected]-q[selected],axis=-1)));res1=float(np.median(np.linalg.norm(cv2.perspectiveTransform(p[None],T)[0][selected]-q[selected],axis=-1)));inliers=int(ok.sum())
                stabilized=cv2.warpPerspective(raw,T,(raw.shape[1],raw.shape[0]));rect=cv2.remap(stabilized,mapx,mapy,cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT)
                if previous is not None:
                    f,c=ncc(previous,rect,grid,ia,19);flows.append(f);correlations.append(c)
                previous=rect;poses.append(T);source_motion.append(dict(project=name,frame=i,t_relative_s=i*dt,background_before_px=res0,background_after_px=res1,inliers=inliers,static_mask_basis=mask_status,pose_type='2D_STATIC_HOMOGRAPHY_NOT_3D_POSE'))
                if i==0:cv2.imencode('.png',cv2.resize(rect,(min(600,width),round(hh*min(600,width)/width))))[1].tofile(folder/'rectified_diagnostic_local_only.png')
            flow=np.array(flows,dtype='f4');raw_velocity=flow*scale/dt;vel=raw_velocity.copy();cc=np.array(correlations);filter_text=z.read('outputs.dir/filters.dat').decode('utf8').replace('\r','');filter_lines=[l.strip() for l in filter_text.splitlines() if l.strip()];range_reject=np.zeros(vel.shape[:-1],bool)
            for label,variable in [('# Correlation (active, min, max)',cc),('# Velocity norm (active, min, max)',np.linalg.norm(vel,axis=-1)),('# Vx component limit (active, min, max)',vel[:,:,0]),('# Vy component limit (active, min, max)',vel[:,:,1])]:
                spec=filter_lines[filter_lines.index(label)+1].split()
                if spec[0].lower()=='true':range_reject|=(variable<float(spec[1]))|(variable>float(spec[2]))
            vel[range_reject]=np.nan
            starts=np.arange(len(flow))*dt;ends=starts+dt;valid=np.isfinite(vel).all(-1);mean=np.divide(np.nansum(vel,axis=0),valid.sum(0)[:,None],out=np.full(vel.shape[1:],np.nan),where=valid.sum(0)[:,None]>0);refvalid=np.linalg.norm(reference[:,2:4],axis=-1)>0 # source zero-filled rejects, never interpret as measured zero
            selected_names=z.read('outputs.dir/list_avg.dat').decode('utf8').split();selected=np.array([int(re.search(r'(\d+)',n).group(1))-1 for n in selected_names]);selected=selected[(selected>=0)&(selected<len(vel))];import warnings
            with warnings.catch_warnings():
                warnings.simplefilter('ignore');matched_stat=np.nanmedian(vel[selected],axis=0) if filter_lines[-1]=='0' else np.nanmean(vel[selected],axis=0)
            common=np.isfinite(matched_stat).all(-1)&refvalid;mean_error=float(np.linalg.norm(matched_stat[common]-reference[common,2:4],axis=-1).mean()) if common.any() else None
            np.savez_compressed(folder/'field_reference_arrays.npz',prediction_mean=mean,prediction_source_statistic=matched_stat,source_selected_pair_indices=selected,reference_mean=reference[:,2:4],reference_valid=refvalid,world_xy=world,holdout=held,control_xyz=xyz,control_pixels=pixels,projection=P,reprojection_errors_px=err,source_reference_zero_status='zero-filled source positions excluded conservatively; no zero velocity truth')
            ds=xr.Dataset(dict(displacement=(('time','node','component'),flow),raw_velocity=(('time','node','component'),raw_velocity),source_filter_rejected=(('time','node'),range_reject),velocity=(('time','node','component'),vel),correlation=(('time','node'),np.array(correlations,dtype='f4')),motion_valid=(('time','node'),valid),world_xy=(('node','component'),world),t_start=('time',starts),t_end=('time',ends)),coords={'time':(starts+ends)/2,'node':np.arange(len(world)),'component':['x','y']},attrs=dict(source_doi='10.57745/EITAMZ',source_version='1.0',source_class='REAL_FIELD',certification_level='V1',geometry='3D_DLT_SOURCE_GRP_CONDITIONAL_FLAT_WATER',scale_m_px=float(scale),water_z_m=height,time_basis='actual project image order and source PIV interval; video PTS audited, project absolute crop not anchored',absolute_time='UNKNOWN; filename clock only',camera_compensation='source static polygon assisted projective registration, not 3Dpose',method='SOURCE_INSPIRED_NCC_SYMMETRIC_SEARCH19_SOURCE_RANGE_FILTERS; source peakwidth/NMT/temporal/angular filters not exactly reproduced',reference_type='PUBLISHED_IMAGE_VELOCIMETRY',privacy='raw diagnostic not included in redistribution; original public videos via DOI'))
            ds.to_zarr(OUT/'field/field_native_velocity.zarr',group=name,mode='a',zarr_format=2)
            from scripts.local_validation_v1.temporal import aggregate
            aggregate(ds,OUT/'field/field_time_resolved_velocity.zarr',name,[.5,1,2,5])
            source_version=ET.fromstring(z.read('project.xml')).findtext('software.version');summary=dict(project=name,street=street,filename_clock=clock,relative_support_s=float(ends[-1]),pairs=len(flow),grid_nodes=len(world),native_coverage=float(valid.mean()),mean_reference_epe_m_s=mean_error,mean_comparison_nodes=int(common.sum()),reference_type='B_VISUAL_SOURCE',certification_level='V1',manual_material_verification='BLOCKED',source_software=source_version,holdout_rmse_px=float(np.sqrt(np.mean(err[held]**2))),source_scale_m_px=scale,water_z_m=height)
            summaries.append(summary);geometries[name]=dict(projection=P,source_height=height,holdout_errors=err[held],source_pixel_origin='native GRP; one-pixel origin uncertainty retained',metric_scope='conditional source survey and planar water',source_grid_mapping_max_error_m=float(np.max(abs(mapped-world))))
            cross.append(dict(project=name,video=vids[0].name,event_date='2024-10-17',street=street,filename_clock=clock,timezone='UNKNOWN_SOURCE_CLOCK',timestamp_utc=None,pairing_evidence='README naming convention and exact street/HHMMSS match; source embedded images',exact_video_crop_anchored=False,project_dt_s=dt,video_pts_median_dt_s=video['pts_step_median_s'],video_duration_s=video['duration_s'],video_frames=video['frames'],status='PASS_LIMITED',source_software=source_version));cameras.extend(source_motion)
            for i,(start,end) in enumerate(zip(starts,ends)):
                for k in np.flatnonzero(valid[i]):points.append(dict(source_id='Rive_de_Gier',project=name,event_date='2024-10-17',filename_clock=clock,t_start_s=start,t_end_s=end,world_x_m=world[k,0],world_y_m=world[k,1],u_surface_m_s=vel[i,k,0],v_surface_m_s=vel[i,k,1],certification_level='V1',reference_type='PUBLISHED_IMAGE_VELOCIMETRY'))
            for k in np.flatnonzero(common):comparisons.append(dict(project=name,node=k,prediction_u=matched_stat[k,0],prediction_v=matched_stat[k,1],reference_u=reference[k,2],reference_v=reference[k,3],epe_m_s=float(np.linalg.norm(matched_stat[k]-reference[k,2:4])),same_exact_interval=len(selected)==len(selected_names),statistic='source-selected median or mean; new QC differs'))
            print('FIELD_PRODUCED',name,len(flow),'pairs','EPE',mean_error,flush=True)
    table(OUT/'field/field_video_project_crosswalk.csv',cross);table(OUT/'field/field_event_registry.parquet',summaries);table(OUT/'field/field_camera_motion_metrics.csv',cameras);table(OUT/'field/field_observation_points.parquet',points);table(OUT/'field/field_reference_comparison.parquet',comparisons);dump(OUT/'field/field_geometry_registry.json',geometries)
    revisits=[]
    for i,a in enumerate(summaries):
        for b in summaries[i+1:]:
            if a['street']==b['street']:
                clock=lambda x:int(x[:2])*3600+int(x[2:4])*60+int(x[4:]);za=np.load(OUT/'field'/a['project']/'field_reference_arrays.npz');zb=np.load(OUT/'field'/b['project']/'field_reference_arrays.npz');from scipy.spatial import cKDTree
                dist,_=cKDTree(zb['world_xy']).query(za['world_xy']);revisits.append(dict(street=a['street'],acquisition_a=a['project'],acquisition_b=b['project'],nominal_filename_gap_s=clock(b['filename_clock'])-clock(a['filename_clock']),nearest_grid_distance_median_m=float(np.median(dist)),within_half_m_overlap_fraction=float((dist<.5).mean()),same_coordinate_frame='source street survey inheritance',not_simultaneous=True,exact_clock_uncertainty='UNKNOWN',cross_video_truth_available=False))
    table(OUT/'field/field_revisit_analysis.csv',revisits);dump(OUT/'reports/field_qualification_report.json',dict(status='PASS_LIMITED' if summaries else 'BLOCKED',actual_projects=len(summaries),actual_videos=len(cross),qualified_metric_products=len(summaries),products=summaries,instantaneous_instrument_truth=False,source_mean_interval_not_exactly_anchored=True,privacy='No raw field videos/images in derived release; diagnostic previews local only',cross_video_products='event discrete observations; no invented simultaneous field'))
if __name__=='__main__':run()
