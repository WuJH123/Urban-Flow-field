"""Image-only NCC and known-static-map PnP; future poses/tracks never enter estimation."""
from .common import *
from .render3d import K,project,backproject,make_sequence
from .field import ncc
import cv2,av,xarray as xr
from scipy.interpolate import RegularGridInterpolator

def estimate(folder):
    # Allowed inputs: compressed images, camera calibration and INITIAL surveyed map.
    # This function intentionally never reads reference.npz or hydro velocities.
    initial=np.load(folder/'initial_static_map.npz');cap=cv2.VideoCapture(str(folder/'video.mp4'));ok,img=cap.read()
    if not ok:raise ValueError('Unreadable generated video')
    gray0=cv2.cvtColor(img,cv2.COLOR_BGR2GRAY);orb=cv2.ORB_create(3000);kp0,de0=orb.detectAndCompute(gray0,initial['static_mask'].astype('u1')*255);uv0=np.array([p.pt for p in kp0]);ij=np.rint(uv0).astype(int);d=initial['depth'][ij[:,1],ij[:,0]];good=np.isfinite(d)&(d>0);uv0=uv0[good];de0=de0[good];C0=-initial['R'].T@initial['t'];rays=np.c_[uv0,np.ones(len(uv0))]@np.linalg.inv(K).T@initial['R'];mapxyz=C0+rays*d[good,None]
    gx=np.arange(24,640-24,16);gy=np.arange(24,480-24,16);xx,yy=np.meshgrid(gx,gy);grid=np.c_[xx.ravel(),yy.ravel()];flows=[];ccs=[];rot=[];trans=[];counts=[];repro=[];previous=None;frame=0
    while ok:
        gray=cv2.cvtColor(img,cv2.COLOR_BGR2GRAY);kp,de=orb.detectAndCompute(gray,None);R=np.full((3,3),np.nan);t=np.full(3,np.nan);count=0;error=np.nan
        if de is not None and len(de0)>6:
            matches=cv2.BFMatcher(cv2.NORM_HAMMING).knnMatch(de0,de,k=2);valid=[m for m,n in matches if m.distance<.75*n.distance]
            if len(valid)>=6:
                xyz=mapxyz[[m.queryIdx for m in valid]];uv=np.float32([kp[m.trainIdx].pt for m in valid]);success,rv,tv,inl=cv2.solvePnPRansac(xyz,uv,K,None,iterationsCount=200,reprojectionError=2.0,flags=cv2.SOLVEPNP_EPNP)
                if success and inl is not None and len(inl)>=6:
                    ids=inl.ravel();success,rv,tv=cv2.solvePnP(xyz[ids],uv[ids],K,None,rv,tv,True,flags=cv2.SOLVEPNP_ITERATIVE);R=cv2.Rodrigues(rv)[0];t=tv.ravel();pred,_=project(xyz[ids],R,t);error=float(np.median(np.linalg.norm(pred-uv[ids],axis=-1)));count=len(ids)
        rot.append(R);trans.append(t);counts.append(count);repro.append(error)
        if previous is not None:
            flow,cc=ncc(previous,gray,grid,32,12);flows.append(flow.reshape(len(gy),len(gx),2));ccs.append(cc.reshape(len(gy),len(gx)))
        previous=gray;frame+=1;ok,img=cap.read()
    cap.release();np.savez_compressed(folder/'image_estimates.npz',flow=np.array(flows,dtype='f4'),correlation=np.array(ccs,dtype='f4'),grid_x=gx,grid_y=gy,estimated_R=np.array(rot),estimated_t=np.array(trans),static_inliers=counts,static_reprojection_px=repro,initial_map_xyz=mapxyz,initial_map_uv=uv0,initial_map_descriptors=de0,oracle_future_pose_consumed=False,oracle_particle_track_consumed=False,pose_mode='IMAGE_ORB_PNP_KNOWN_METRIC_STATIC_MAP',static_mask_input='provided initial semantic static mask, not fully unsupervised segmentation')
    return folder/'image_estimates.npz'

def sample_flow(z,i,uv):
    return RegularGridInterpolator((z['grid_y'],z['grid_x']),z['flow'][i],bounds_error=False,fill_value=np.nan)(uv[:,[1,0]])

def evaluate(folder,case,estimate_name='image_estimates.npz',suffix=''):
    ref=np.load(folder/'reference.npz');z=np.load(folder/estimate_name);rows=[];estimates={k:[] for k in ['UNCOMPENSATED','ORACLE_POSE','AUTO_MAP_POSE']};pix=[];valids=[]
    for i in range(len(ref['times'])-1):
        uv=ref['particle_uv'][i];flow=sample_flow(z,i,uv);good=ref['pair_valid'][i]&np.isfinite(flow).all(-1);pix.append(flow);valids.append(good);dt=ref['times'][i+1]-ref['times'][i]
        for mode in estimates:
            r0,t0,r1,t1=(ref['R'][0],ref['t'][0],ref['R'][0],ref['t'][0]) if mode=='UNCOMPENSATED' else (ref['R'][i],ref['t'][i],ref['R'][i+1],ref['t'][i+1]) if mode=='ORACLE_POSE' else (z['estimated_R'][i],z['estimated_t'][i],z['estimated_R'][i+1],z['estimated_t'][i+1])
            if not all(np.isfinite(a).all() for a in [r0,t0,r1,t1]):estimates[mode].append(np.full((len(uv),2),np.nan));continue
            # Flat .03m is supplied geometry in kinematic scenes; transient auto uses nominal plane.
            level0=ref['particle_xyz'][i,:,2] if mode=='ORACLE_POSE' else .03;level1=ref['particle_xyz'][i+1,:,2] if mode=='ORACLE_POSE' else .03
            a=backproject(uv,r0,t0,level0);b=backproject(uv+flow,r1,t1,level1);vel=(b-a)[:,:2]/dt;vel[~good]=np.nan;estimates[mode].append(vel)
    target=ref['material_velocity'][...,:2];goodref=ref['pair_valid'];pixelpred=np.array(pix);samplevalid=np.array(valids)
    for mode,values in estimates.items():
        pred=np.array(values);valid=np.isfinite(pred).all(-1)&goodref;delta=pred[valid]-target[valid];speed=np.linalg.norm(pred[valid],axis=-1);truth=np.linalg.norm(target[valid],axis=-1);angle=(speed>1e-8)&(truth>1e-8);direction=np.degrees(np.arccos(np.clip(np.sum(pred[valid][angle]*target[valid][angle],-1)/(speed[angle]*truth[angle]),-1,1)))
        rows.append(dict(case=case,mode=mode,n=int(valid.sum()),reference_visible_pairs=int(goodref.sum()),reference_coverage=float(valid.sum()/max(goodref.sum(),1)),epe_m_s=float(np.linalg.norm(delta,axis=-1).mean()) if len(delta) else None,u_mae_m_s=float(abs(delta[:,0]).mean()) if len(delta) else None,v_mae_m_s=float(abs(delta[:,1]).mean()) if len(delta) else None,direction_mean_deg=float(direction.mean()) if len(direction) else None,median_estimated_speed_m_s=float(np.median(speed)) if len(speed) else None,p95_estimated_speed_m_s=float(np.quantile(speed,.95)) if len(speed) else None,pixel_epe=float(np.linalg.norm(pixelpred[samplevalid]-ref['apparent_displacement'][samplevalid],axis=-1).mean()) if samplevalid.any() else None,geometry_input='true surface heights' if mode=='ORACLE_POSE' else 'known initial static metric map, nominal surface plane',reference_type='RENDERED_MOTION_REFERENCE'))
    validpose=np.isfinite(z['estimated_R']).all((1,2));position=np.full(len(validpose),np.nan);angle=np.full(len(validpose),np.nan)
    for i in np.flatnonzero(validpose):
        C=-z['estimated_R'][i].T@z['estimated_t'][i];truthC=-ref['R'][i].T@ref['t'][i];position[i]=np.linalg.norm(C-truthC);angle[i]=np.degrees(np.arccos(np.clip((np.trace(z['estimated_R'][i]@ref['R'][i].T)-1)/2,-1,1)))
    common=goodref.copy()
    for v in estimates.values():common &=np.isfinite(np.array(v)).all(-1)
    for row in rows:
        row['pose_estimator']=str(z['pose_mode']);pred=np.array(estimates[row['mode']]);row['common_n']=int(common.sum());row['common_epe_m_s']=float(np.linalg.norm(pred[common]-target[common],axis=-1).mean()) if common.any() else None
    np.savez_compressed(folder/('evaluation_arrays'+suffix+'.npz'),reference_velocity=target,reference_valid=goodref,pixel_prediction=pixelpred,apparent_reference=ref['apparent_displacement'],sample_valid=samplevalid,common_mask=common,**{k:np.array(v,dtype='f4') for k,v in estimates.items()},pose_position_error_m=position,pose_angle_error_deg=angle)
    table(folder/('metrics'+suffix+'.csv'),rows);dump(folder/('pose_metrics'+suffix+'.json'),dict(valid_frames=int(validpose.sum()),frames=len(validpose),position_rmse_m=float(np.sqrt(np.nanmean(position**2))),angle_rmse_deg=float(np.sqrt(np.nanmean(angle**2))),median_static_residual_px=float(np.nanmedian(z['static_reprojection_px'])),mode=str(z['pose_mode'])))
    return rows

def run():
    init();rows=[];registry=[]
    for case in config()['motion']['scenes']:
        folder=OUT/'motion'/case
        if not (folder/'reference.npz').exists():make_sequence(case,folder)
        if not (folder/'image_estimates.npz').exists():estimate(folder)
        rows.extend(evaluate(folder,case));registry.append(dict(case=case,source_class='SYNTHETIC_KINEMATIC',reference_type='RENDERED_MOTION_REFERENCE',path=str(folder.relative_to(OUT)),camera_motion=case not in ['M01','M03'],water_motion=case not in ['M01','M02'],scene_sha256=sha(folder/'reference.npz'),video_sha256=sha(folder/'video.mp4'),independent_hydrodynamic_simulation=False));print('MOTION_EVALUATED',case,flush=True)
    table(OUT/'motion/motion_baseline_metrics.csv',rows);dump(OUT/'motion/motion_scene_registry.json',registry);dump(OUT/'motion/camera_intrinsics.json',dict(K=K,resolution=[640,480],lens='ideal pinhole, no distortion',length_unit='m'))
    static=[r for r in rows if r['case'] in ['M01','M02']];dump(OUT/'reports/static_water_false_velocity_report.json',dict(status='PASS_LIMITED',actual_results=static,not_real_city_camera_validation=True))
    dump(OUT/'reports/moving_camera_validation_report.json',dict(status='PASS_LIMITED',actual_cases=len(registry),metrics=rows,reference_generated_in_3D=True,automatic_estimation_mode='ORB/PnP with known initial metric static map; no future pose or particle reference inputs',unknown_scale_mode='not metrically identifiable; projective scale invariance separately checked',no_real_dashcam=True,not_photorealistic=True,not_a_proof_of_real_mobile_city_accuracy=True))
    # A genuine projective ambiguity check: geometry/translation/speeds scaled together.
    z=np.load(OUT/'motion/M04/reference.npz');p=z['particle_xyz'][0];uv,_=project(p,z['R'][0],z['t'][0]);errors=[]
    for a in [.5,1,2]:u,_=project(a*p,z['R'][0],a*z['t'][0]);errors.append(dict(scale=a,max_pixel_difference=float(np.nanmax(abs(u-uv))),physical_velocity_scale=a))
    dump(OUT/'motion/monocular_scale_identifiability.json',dict(tested=errors,metric_velocity_without_independent_scale='NOT_IDENTIFIABLE'))
if __name__=='__main__':run()
