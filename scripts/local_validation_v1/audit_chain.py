"""Independent replay of the actual hydro -> camera observation -> target interface.

No production helper and no producer PASS flag is imported. This is an exposed
regression/measurement-operator audit, not an additional blind test acquisition.
"""
from pathlib import Path
import argparse,json,hashlib
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree
from scipy.interpolate import RegularGridInterpolator

def load(path):
    with np.load(path) as file:return {name:file[name] for name in file.files}

def run(root=None,write=True):
    root=Path(root) if root else Path(__file__).resolve().parents[2];base=root/'local_validation_v1';checks=[];rows=[];qc=[]
    a=load(base/'reconstruction/B_IMAGE_ESTIMATED_R02_SINGLE_PATH_inputs.npz');reference=load(base/'reconstruction/B_IMAGE_ESTIMATED_R02_SINGLE_PATH_reference.npz');hyd=load(base/'transient/S02_dx0.4_dt0.2_dry1mm_boundaryfix.npz');background=load(base/'transient/S02_BACKGROUND_dx0.4_dt0.2_dry1mm_boundaryfix.npz')
    distance,nodes=cKDTree(hyd['xy']).query(a['xy']);checks.append(dict(check='reference_node_coordinate_identity',passed=bool(np.max(distance)<1e-10),maximum_m=float(np.max(distance))))
    def interval_average(source):
        values=[]
        for left,right in zip(a['t_start'],a['t_end']):
            indices=[int(np.argmin(abs(source['times']-t))) for t in [left,(left+right)/2,right]]
            if not np.allclose(source['times'][indices],[left,(left+right)/2,right],atol=1e-10):raise ValueError('Reference time does not match benchmark support')
            values.append((source['values'][indices[0],nodes,2:4].astype('f8')+2*source['values'][indices[1],nodes,2:4]+source['values'][indices[2],nodes,2:4])/4)
        return np.asarray(values)
    target=interval_average(hyd);bg=interval_average(background);domain=a['known_water_domain_mask'];target_delta=float(np.max(abs(target[domain]-reference['target'][domain])));background_delta=float(np.max(abs(bg-a['background_prediction'])))
    checks.extend([dict(check='target_from_original_hydraulic_samples',passed=target_delta<1e-6,max_difference_m_s=target_delta),dict(check='background_from_separate_hydraulic_run',passed=background_delta<1e-6,max_difference_m_s=background_delta),dict(check='background_not_identical_to_reference',passed=not np.allclose(target[domain],bg[domain]),mean_difference_m_s=float(np.linalg.norm(target[domain]-bg[domain],axis=-1).mean())),dict(check='time_available_at_interval_end',passed=bool(np.array_equal(a['available_at'],a['t_end'])))])
    cameras={};max_delta=[];footprint_violations=0
    for camera in ['FORWARD','TURN']:
        folder=base/'transient/coupled_rk2'/camera;z=load(folder/'image_estimates_klt.npz');initial=load(folder/'initial_static_map.npz');K=initial['K'];inverse=np.linalg.inv(K);estimates=[];allowed=[]
        for i,dt in enumerate(a['t_end']-a['t_start']):
            R0,R1=z['estimated_R'][i:i+2];t0,t1=z['estimated_t'][i:i+2];points=np.c_[a['xy'],np.full(len(nodes),.03)];cam=points@R0.T+t0;uvw=cam@K.T;uv=uvw[:,:2]/uvw[:,2,None];flow=RegularGridInterpolator((z['grid_y'],z['grid_x']),z['flow'][i],bounds_error=False,fill_value=np.nan)(uv[:,::-1]);endpoint_uv=uv+flow;center=-R1.T@t1;ray=np.c_[endpoint_uv,np.ones(len(nodes))]@inverse.T@R1;scale=(.03-center[2])/ray[:,2];end=center+ray*scale[:,None];vel=(end[:,:2]-a['xy'])/dt;estimates.append(vel)
            uvw1=(points@R1.T+t1)@K.T;uv1=uvw1[:,:2]/uvw1[:,2,None];inside=(cam[:,2]>0)&(uvw1[:,2]>0)&(uv[:,0]>=25)&(uv[:,0]<615)&(uv[:,1]>=25)&(uv[:,1]<455)&(uv1[:,0]>=25)&(uv1[:,0]<615)&(uv1[:,1]>=25)&(uv1[:,1]<455);allowed.append(inside)
        cameras[camera]=np.asarray(estimates)
        if camera=='FORWARD':
            selected=a['observed_mask'];delta=np.linalg.norm(cameras[camera][selected]-a['observed_values'][selected],axis=-1);max_delta.append(float(delta.max()));footprint_violations=int((selected&~np.asarray(allowed)).sum());checks.append(dict(check='single_path_image_motion_to_metric_input',passed=max_delta[-1]<1e-6,max_difference_m_s=max_delta[-1]));checks.append(dict(check='accepted_observations_in_two_frame_frustum',passed=footprint_violations==0,violations=footprint_violations))
    for mechanism in ['R02_SINGLE_PATH','R03_ASYNC_PATHS','R04_DEPTH_0.08','R04_DEPTH_0.15','R04_DEPTH_0.25']:
        context='B_IMAGE_ESTIMATED_'+mechanism;z=load(base/'reconstruction'/(context+'_inputs.npz'));r=load(base/'reconstruction'/(context+'_reference.npz'));mask=z['observed_mask'];prediction=cameras['FORWARD'] if mechanism=='R02_SINGLE_PATH' else np.where((np.arange(len(mask))%2==0)[:,None,None],cameras['FORWARD'],cameras['TURN']);d=float(np.max(abs(prediction[mask]-z['observed_values'][mask])))
        checks.append(dict(check='actual_path_observation_assignment_'+mechanism,passed=d<1e-6,max_difference_m_s=d));obs=z['observed_values'][mask];truth=r['target'][mask];background_values=z['background_prediction'][mask];err=np.linalg.norm(obs-truth,axis=-1);berr=np.linalg.norm(background_values-truth,axis=-1);ti,ni=np.where(mask);end=z['xy'][ni]+obs*(z['t_end']-z['t_start'])[ti,None];inside_solid=(end[:,0]>5)&(end[:,0]<7)&(end[:,1]>1.5)&(end[:,1]<2.5)
        checks.append(dict(check='context_target_from_original_hydro_'+mechanism,passed=bool(np.allclose(r['target'][domain],target[domain],rtol=1e-6,atol=1e-6))))
        rows.append(dict(context=context,observed_intervals=int(mask.sum()),observed_EPE_m_s=float(err.mean()),background_same_observed_support_EPE_m_s=float(berr.mean()),fraction_observed_vectors_better_than_background=float((err<berr).mean()),median_observed_speed_m_s=float(np.median(np.linalg.norm(obs,axis=-1))),estimated_endpoint_inside_solid=int(inside_solid.sum()),interpretation='Observed image errors include pose, nominal plane, NCC and spatial/Lagrangian versus cell-interval support differences; endpoint-in-solid is a diagnostic, no test-time censoring'))
        qc.extend(dict(context=context,time_index=int(t),node_index=int(n),t_start_s=float(z['t_start'][t]),t_end_s=float(z['t_end'][t]),estimated_endpoint_inside_solid=bool(flag),physical_quality_status='REJECT_FOR_CERTIFIED_METRIC_USE' if flag else 'UNKNOWN_POSE_AND_MATERIAL_QUALITY',quality_basis='estimated displacement endpoint versus supplied static building footprint; no target velocity used',frozen_benchmark_input_retained=True) for t,n,flag in zip(ti,ni,inside_solid))
    result=dict(all_passed=all(x['passed'] for x in checks),checks=checks,observation_diagnostics=rows,target_operator='Composite trapezoidal temporal average of Eulerian cell velocities at t0, midpoint, t1; not exact continuous-time ground truth',image_operator='NCC image displacement plus estimated endpoint poses, known initial metric map and nominal z=.03m; no future true camera pose or true velocity used in replay',split_scope='already exposed S02 regression; diagnostics do not tune thresholds or change frozen predictions',real_city_to_simulation_relation='real field, lab tracks and generated prototype are distinct evidence sources, not a claim of reconstructing the measured Rive-de-Gier event')
    if write:
        folder=base/'validation';folder.mkdir(exist_ok=True);(folder/'end_to_end_interface_audit.json').write_text(json.dumps(result,indent=2,ensure_ascii=False,allow_nan=False),encoding='utf8');pd.DataFrame(rows).to_csv(folder/'observation_background_error_decomposition.csv',index=False,encoding='utf-8-sig');(base/'quality').mkdir(exist_ok=True);pd.DataFrame(qc).to_parquet(base/'quality/mobile_observation_geometry_qc.parquet',index=False)
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root');a=p.parse_args();result=run(a.root);print(json.dumps(result,ensure_ascii=True));raise SystemExit(0 if result['all_passed'] else 1)
