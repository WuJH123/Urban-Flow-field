"""Geometry error structure and conditional propagation, never reprojection/dt."""
from .revised_common import *
import cv2
from .liege import project_camera
from .verify_science import refit_dlt
def apply_h(h,p):
    p=np.asarray(p);q=np.c_[p.reshape(-1,2),np.ones(p.size//2)]@h.T;return (q[:,:2]/q[:,2,None]).reshape(p.shape)
def local_jacobian(h,p):
    base=apply_h(h,p);return np.stack([apply_h(h,p+[1e-3,0])-base,apply_h(h,p+[0,1e-3])-base],-1)/1e-3
def plane_inverse(camera,z):return np.linalg.inv(np.c_[camera[:,:2],camera[:,2]*z+camera[:,3]])
def run():
    init_revised();c=protocol();rng=np.random.default_rng(c['geometry']['seed']);n=c['geometry']['bootstrap_replicates'];rows=[];budget=[]
    # W-B candidate identities remain hypotheses, even when a local scale is stable.
    d=pd.read_csv(OUT/'calibration/washtreet_control_identity_audit.csv');p=d[['pixel_col','pixel_row']].values;w=d[['world_X_m','world_Y_m']].values;hold=d.heldout.values;h,_=cv2.findHomography(p[~hold],w[~hold],0);world=apply_h(h,p);res=world-w;translation=res[~hold].mean(0);centered=res-translation;held=np.flatnonzero(hold)
    for i in held:
        for j in held:
            if j<=i:continue
            observed=float(np.linalg.norm(w[j]-w[i]));reconstructed=float(np.linalg.norm(world[j]-world[i]));rows.append(dict(source='WASHTREET_W_B',point_i=int(d.point_id.iloc[i]),point_j=int(d.point_id.iloc[j]),source_distance_m=observed,reconstructed_distance_m=reconstructed,relative_error=(reconstructed-observed)/observed,independent_identity_verified=False,status='CANDIDATE_HELDOUT_SURVEY_DISTANCE_NOT_INDEPENDENT_CERTIFICATION'))
    xx,yy=np.meshgrid(np.linspace(p[:,0].min(),p[:,0].max(),9),np.linspace(p[:,1].min(),p[:,1].max(),7));samples=np.c_[xx.ravel(),yy.ravel()];hull=cv2.convexHull(p.astype('f4'));inside=np.array([cv2.pointPolygonTest(hull,tuple(q),False)>=0 for q in samples]);samples=samples[inside];jac=local_jacobian(h,samples);unit_displacements=np.array([[1.,0],[0,1.],[5,0],[0,5.]]);baseline=np.stack([(apply_h(h,samples+dp)-apply_h(h,samples))/.04 for dp in unit_displacements],axis=1)
    diagnostics=[]
    for sd in c['geometry']['assumed_pixel_perturbation_sd']:
        velocities=[];positions=[];jacobians=[]
        for k in range(n):
            indices=rng.choice(np.flatnonzero(~hold),(~hold).sum(),replace=True);perturbed=p[indices]+rng.normal(0,sd,(len(indices),2));candidate,_=cv2.findHomography(perturbed,w[indices],0)
            if candidate is None:continue
            positions.append(apply_h(candidate,samples));jacobians.append(local_jacobian(candidate,samples));velocities.append(np.stack([(apply_h(candidate,samples+dp)-apply_h(candidate,samples))/.04 for dp in unit_displacements],axis=1))
        v=np.asarray(velocities);pos=np.asarray(positions);jj=np.asarray(jacobians);scale=np.linalg.svd(jj,compute_uv=False);base_scale=np.linalg.svd(jac,compute_uv=False);rel=scale/base_scale-1;speed=np.linalg.norm(v-baseline,axis=-1);dot=np.sum(v*baseline,axis=-1);angle=np.degrees(np.arccos(np.clip(dot/np.maximum(np.linalg.norm(v,axis=-1)*np.linalg.norm(baseline,axis=-1),1e-30),-1,1)));dispersion=np.std(v,axis=0);position_sd=np.sqrt(np.var(pos,axis=0).sum(-1))
        np.savez_compressed(REV/'calibration'/f'washtreet_WB_geometry_sensitivity_sd{sd:g}.npz',sample_pixel=samples,baseline_h=h,baseline_jacobian=jac,baseline_velocity=baseline,unit_displacements_px=unit_displacements,bootstrap_velocity=v.astype('f4'),bootstrap_position=pos.astype('f4'),bootstrap_jacobian=jj.astype('f4'),assumed_pixel_sd=sd,calibrated_probability=False)
        budget.append(dict(source='WASHTREET_W_B',scenario=f'candidate_bootstrap_pixel_sd{sd:g}',replicates=len(v),position_sensitivity_sd_m_median=float(np.median(position_sd)),local_scale_relative_p95_abs=float(np.quantile(abs(rel),.95)),velocity_sensitivity_p95_m_s=float(np.quantile(speed,.95)),direction_sensitivity_p95_deg=float(np.quantile(angle,.95)),geometry_uncertainty_m=None,scale_uncertainty_fraction=None,velocity_uncertainty_m_s=None,status='CONDITIONAL_SENSITIVITY_NOT_CALIBRATED_UQ',identity_verified=False,water_plane_verified=False))
    # A fixed map translation changes positions but exactly cancels in a difference.
    shift=np.array([.01,-.02]);basep=apply_h(h,samples);shifted=(apply_h(h,samples+[1,0])+shift-(basep+shift))/.04;original=(apply_h(h,samples+[1,0])-basep)/.04;translation_effect=float(np.max(abs(shifted-original)))
    table(REV/'calibration/washtreet_candidate_distance_metrics.csv',rows);dump(REV/'calibration/washtreet_residual_structure.json',dict(fit_translation_component_m=translation,heldout_position_rmse_m=float(np.sqrt(np.mean(np.sum(res[hold]**2,-1)))),heldout_after_constant_translation_rmse_m=float(np.sqrt(np.mean(np.sum(centered[hold]**2,-1)))),constant_position_translation_does_not_equal_velocity_error=True,constant_shift_velocity_effect_max_m_s=translation_effect,raw_pixel_rmse_is_not_displacement_error=True,world_positions=world,residuals_m=res,identity_status='candidate identity unresolved',water_elevation_sensitivity='NOT_IDENTIFIABLE_FOR_PLANAR_MAP_WITHOUT_HEIGHT/CAMERA_INFO'))
    # Liège: independently measured3D GRP, sourceZ.1, actual new mean displacement samples.
    a=np.loadtxt(OUT/'calibration/liege/BU_P1_GRP.dat',skiprows=3);hold=np.arange(len(a))%5==0;camera=refit_dlt(a[~hold,:3],a[~hold,3:5]);z=np.load(OUT/'references/liege_v03_mean_comparison.npz');valid=np.flatnonzero(np.isfinite(z['prediction']).all(-1));ids=valid[np.linspace(0,len(valid)-1,min(120,len(valid))).astype(int)];paper=z['world_xy'][ids];flow=z['prediction'][ids];fudaa=paper[:,::-1];delta=flow[:,::-1]*.04;start=project_camera(np.c_[fudaa,np.full(len(ids),.1)],camera);end=project_camera(np.c_[fudaa+delta,np.full(len(ids),.1)],camera)
    for sd in c['geometry']['assumed_pixel_perturbation_sd']:
        velocities=[];positions=[]
        for k in range(n):
            indices=rng.choice(np.flatnonzero(~hold),(~hold).sum(),replace=True)
            try:cam=refit_dlt(a[indices,:3],a[indices,3:5]+rng.normal(0,sd,(len(indices),2)))
            except (ValueError,np.linalg.LinAlgError):continue
            inv=plane_inverse(cam,.1);positions.append(apply_h(inv,start)[:,::-1]);velocities.append(((apply_h(inv,end)-apply_h(inv,start))/.04)[:,::-1])
        v=np.asarray(velocities);pos=np.asarray(positions);error=np.linalg.norm(v-flow,axis=-1);possd=np.sqrt(np.var(pos,axis=0).sum(-1));np.savez_compressed(REV/'calibration'/f'liege_geometry_sensitivity_sd{sd:g}.npz',source_pixel_start=start,source_pixel_end=end,baseline_velocity=flow,baseline_position=paper,bootstrap_velocity=v.astype('f4'),bootstrap_position=pos.astype('f4'),assumed_pixel_sd=sd,dt_s=.04,calibrated_probability=False)
        budget.append(dict(source='Liege_BU_P1_A1',scenario=f'GRP_bootstrap_pixel_sd{sd:g}',replicates=len(v),position_sensitivity_sd_m_median=float(np.median(possd)),velocity_sensitivity_p95_m_s=float(np.quantile(error,.95)),geometry_uncertainty_m=None,scale_uncertainty_fraction=None,velocity_uncertainty_m_s=None,status='CONDITIONAL_GRP_SENSITIVITY_UNMODELED_LENS_AND_PLANE',identity_verified='sourceGRP and image markers, source documentation origin conflict resolved',water_plane_verified='source nominalZ.1, uncertainty unknown'))
    height=[]
    for offset in c['geometry']['liege_water_height_offsets_m']:
        inverse=plane_inverse(camera,.1+offset);v=((apply_h(inverse,end)-apply_h(inverse,start))/.04)[:,::-1];height.append(dict(source='Liege',assumed_water_z_m=.1+offset,offset_m=offset,mean_velocity_difference_m_s=float(np.linalg.norm(v-flow,axis=-1).mean()),assumption='height perturbation scenario, not measured uncertainty'))
    table(REV/'calibration/water_height_sensitivity.csv',height);table(REV/'reports/geometry_uncertainty_budget.csv',budget)
    # Absolute scale of one pixel differs across actual processing chains.
    velocity_budget=[]
    for name,scale,dt,scope in [('WASHTREET_W_A',.001,.04,'source inherited metric visual velocity'),('Liege_rectified',.001,.04,'conditional new camera rectification'),('Perks_Bradano',.009,1/24,'source stabilized image scale'),('Perks_Noce',.009,1/12,'source nominal image scale'),('Tiber_nominal_only',.016,1/6.95,'known acquisition timing/scale limitations; not certified velocity')]:velocity_budget.append(dict(source=name,scale_m_px=scale,nominal_dt_s=dt,one_px_velocity_sensitivity_m_s=scale/dt,displacement_uncertainty_px=None,timing_uncertainty_s=None,scale_uncertainty_fraction=None,velocity_uncertainty_m_s=None,scope=scope,interpretation='unit sensitivity is not measurement error or confidence interval'))
    b=np.load(OUT/'references/v02/01_particles.npz');velocity_budget.append(dict(source='Bodart_ortho_actual_camera',scale_m_px=float(b['scale_m_per_pixel']),nominal_dt_s=float(np.median(b['t_end']-b['t_start'])),one_px_velocity_sensitivity_m_s=float(b['scale_m_per_pixel']/np.median(b['t_end']-b['t_start'])),velocity_uncertainty_m_s=None,scope='source camera, reference time convention conditional',interpretation='actual processed scale, not paper-wide universal number'))
    table(REV/'reports/velocity_uncertainty_budget.csv',velocity_budget);print('REVISED_GEOMETRY_MC',len(budget),'scenarios; translation effect',translation_effect,flush=True)
    dump(REV/'uncertainty/reference_covariance_scope.json',dict(visual_estimate_reference_covariance='UNKNOWN; shared original imagery and geometry can correlate errors',combined_difference_uncertainty='UNKNOWN; independence not assumed',mean_random_SE_not_total_measurement_uncertainty=True,bootstrap_sensitivity_not_calibrated_CI=True))
if __name__=='__main__':run()
