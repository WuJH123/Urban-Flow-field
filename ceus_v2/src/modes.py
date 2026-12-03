"""Image-only segmentation proxy vs supplied initial segmentation, same estimator.

Still requires the synthetic initial metric map correspondences. This proxy is
not field-operational certification. No future pose/depth mask is inferred here.
"""
from .common import *
from .fusion import map_geometry,state,observation_operator,solve
import cv2,shutil

def run():
    from scripts.city_production_v11 import motion as mo
    source=OUT/'experiments/hydrodynamics/city';dest=OUT/'experiments/mobile_sensing/operational_proxy';dest.mkdir(exist_ok=True)
    for directory,files in [('spatial',['terrain_samples.npz','model_buildings.npz']),('transient',['domain_geometry.json'])]:
        (dest/directory).mkdir(exist_ok=True)
        for name in files:shutil.copy2(source/directory/name,dest/directory/name)
    mo.OUT=dest;metrics=[];obs=[]
    for case in ['CEUS_H06','CEUS_H07']:
        scene=mo.Scene(load(source/'transient'/f'{case}_dx3_dt1_cfl0.9.npz'))
        for old in sorted((source/'motion').glob(case+'_*')):
            folder=dest/old.name;folder.mkdir(exist_ok=True)
            for name in ['video.mp4','reference.npz']:
                if not (folder/name).exists():shutil.copy2(old/name,folder/name)
            if not (folder/'image_estimates.npz').exists():
                cap=cv2.VideoCapture(str(folder/'video.mp4'));ok,im=cap.read();cap.release()
                if not ok:raise ValueError('Proxy video unreadable')
                m=load(old/'initial_static_map.npz');chroma=im.max(-1).astype(float)-im.min(-1);m['static_mask']=(chroma<12)&(im.mean(-1)<220);m['water_mask']=(im[:,:,0].astype(float)-im[:,:,2]>35)&(im[:,:,0].astype(float)-im[:,:,1]>15)&(im.mean(-1)<150);m['segmentation_source']='first compressed image chromaticity, no target mask';np.savez_compressed(folder/'initial_static_map.npz',**m);mo.estimate(folder)
            rr,oo=mo.evaluate(folder,scene,folder.name)
            metrics.extend(dict(r,case=case,segmentation='IMAGE_CHROMATICITY_PROXY') for r in rr)
            obs.extend(dict(r,hydraulic_scenario_id=case,camera_path_id=old.name.split('_')[-2]) for r in oo)
        print('OPERATIONAL_PROXY',case,flush=True)
    table(OUT/'tables/operational_proxy_pose_metrics.csv',metrics);o=table(OUT/'data_processed/operational_proxy_observations.parquet',obs);model=json.loads((OUT/'configs/frozen_fusion_model.json').read_text(encoding='utf8'));geo=map_geometry();rows=[]
    for case in ['CEUS_H06','CEUS_H07']:
        h=load(source/'transient'/f'{case}_dx3_dt1_cfl0.9.npz');b=load(source/'transient'/f'{case}_BG_dx3_dt1_cfl0.9.npz');xy,ts,target,bg,ids=state(h,b);q=o[o.hydraulic_scenario_id==case];q=q.iloc[::max(1,int(np.ceil(len(q)/500)))];H,q=observation_operator(q,xy,ts,geo)
        if not len(q):rows.append(dict(case=case,mode='OPERATIONAL_PROXY_RENDER_ONLY',status='NO_OBSERVATIONS'));continue
        pred,diag=solve(H,q,bg,xy,ts,geo,model,'topology_fusion');wet=target[:,:,0]>.001;err=np.linalg.norm(pred-target[:,:,2:4],axis=-1);base=np.linalg.norm(bg[:,:,2:4]-target[:,:,2:4],axis=-1);rows.append(dict(case=case,mode='OPERATIONAL_PROXY_RENDER_ONLY',status='COMPUTED',n_observations=len(q),EPE_m_s=err[wet].mean(),background_EPE_m_s=base[wet].mean(),gain_fraction=1-err[wet].mean()/base[wet].mean(),reference_segmentation_consumed=False,remaining_assumption='supplied initial metric pixel-map correspondences; render-specific color segmentation; covariance from map-assisted development; not field ready'));np.savez_compressed(OUT/f'experiments/fusion/{case}_operational_proxy.npz',prediction=pred,target=target[:,:,2:4],reference_wet_evaluation=wet,background=bg[:,:,2:4],xy=xy,times=ts);table(OUT/f'experiments/fusion/{case}_operational_proxy_input.parquet',q)
    table(OUT/'tables/operational_proxy_fusion_metrics.csv',rows)
    primary=pd.read_csv(OUT/'tables/fusion_metrics.csv');oracle=pd.read_csv(OUT/'tables/mobile_capacity_metrics.csv');combined=[]
    for r in primary[(primary.mechanism=='ALL')&(primary.method=='topology_fusion')].itertuples():combined.append(dict(case=r.case,mode='MAP_ASSISTED',EPE_m_s=r.EPE_m_s,gain_fraction=r.gain_fraction,scope='initial supplied metric map and segmentation; actual image NCC estimates'))
    for r in oracle[(oracle.variant=='BASE')&(oracle.method=='topology_fusion')].itertuples():combined.append(dict(case=r.case,mode='ORACLE_OPERATOR_CAPACITY',EPE_m_s=r.EPE_m_s,gain_fraction=r.gain_fraction,scope='operator-consistent known-noise reference control; not image algorithm'))
    for r in rows:combined.append(dict(case=r['case'],mode=r['mode'],EPE_m_s=r.get('EPE_m_s'),gain_fraction=r.get('gain_fraction'),scope=r.get('remaining_assumption')))
    table(OUT/'tables/mode_comparison.csv',combined);dump(OUT/'validation/mode_scope.json',dict(primary_hypothesis='unchanged original image MAP_ASSISTED tests',operational_proxy='post-primary image-segmentation sensitivity, not new independent test',proxy_segmentation='render colors from compressed first image; no reference water mask input',initial_map='still supplied exact synthetic correspondence; not field-operative pose initialization',oracle='capacity upper-control only; not an operational observation',comparability='different evidence/inputs; not a common-support algorithm ranking'))
if __name__=='__main__':run()
