"""Post-holdout mechanistic diagnostics, explicitly oracle/operator controls.

These isolate potential information gain; they cannot certify image observations.
The original image-only heldout outcomes remain unchanged in fusion_metrics.csv.
"""
from .common import *
from .fusion import state,map_geometry,observation_operator,solve
import copy

def run():
    model=json.loads((OUT/'configs/frozen_fusion_model.json').read_text(encoding='utf8'));geo=map_geometry();rows=[];root=OUT/'experiments/hydrodynamics/city'
    variants=[('BASE',1.,.05,1.,'ALL'),('LOW_COVERAGE',.1,.05,1.,'ALL'),('HALF_COVERAGE',.5,.05,1.,'ALL'),('ACCURATE',1.,.01,1.,'ALL'),('NOISY',1.,.3,1.,'ALL'),('SMALL_BG_ERROR',1.,.05,.5,'ALL'),('LARGE_BG_ERROR',1.,.05,2.,'ALL'),('FIXED',1.,.05,1.,'FIXED'),('REVISIT',1.,.05,1.,'REVISIT'),('ASYNC',1.,.05,1.,'ASYNC')]
    dump(OUT/'configs/mechanism_diagnostics.json',dict(status='EXPLORATORY_POST_PRIMARY_TEST',selection='fixed illustrative physical factors, not optimized for positive gain',variants=variants,mode='ORACLE_OPERATOR_CAPACITY',observation='H applied to numerical state + explicitly seeded synthetic noise; not a video-estimator result',background='counterfactual perturbation magnitude relative to original reference-background discrepancy; target construction allowed only in oracle control'))
    for case in ['CEUS_H06','CEUS_H07']:
        h=load(root/'transient'/f'{case}_dx3_dt1_cfl0.9.npz');b=load(root/'transient'/f'{case}_BG_dx3_dt1_cfl0.9.npz');xy,ts,target,bg,ids=state(h,b);observations=[]
        for folder in sorted((root/'motion').glob(case+'_*')):
            r=load(folder/'reference.npz');path=folder.name.split('_')[-2]
            for i,j in zip(*np.where(r['grid_visible_pair'])):
                observations.append(dict(clip_id=folder.name,camera_path_id=path,pair_index=i,sample_index=j,world_x_m=r['grid_world_xyz'][i,j,0],world_y_m=r['grid_world_xyz'][i,j,1],t_start_s=r['times'][i],t_end_s=r['times'][i+1],time_s=r['times'][i:i+2].mean(),correlation=1.,u_surface_m_s=r['grid_material_velocity'][i,j,0],v_surface_m_s=r['grid_material_velocity'][i,j,1]))
        o=pd.DataFrame(observations);o=o.iloc[::max(1,int(np.ceil(len(o)/600)))];H,q=observation_operator(o,xy,ts,geo);physical=q[['u_surface_m_s','v_surface_m_s']].to_numpy();operator=H@target[:,:,2:4].reshape(-1,2);table(OUT/f'experiments/mobile_sensing/{case}_oracle_footprint_input.parquet',q)
        dump(OUT/f'validation/{case}_operator_representation_error.json',dict(n=len(q),coarse_operator_vs_render_material_EPE_m_s=np.linalg.norm(physical-operator,axis=1).mean(),interpretation='actual footprint/material vs coarse operator difference; capacity experiments below use operator-consistent synthetic observations'))
        for label,coverage,noise,bfactor,path in variants:
            qq=q.copy()
            if path in ['FIXED','REVISIT']:qq=qq[qq.camera_path_id==path]
            if path=='ASYNC':qq=qq[[{15:'FORWARD',45:'TURN',80:'FIXED',135:'REVISIT'}.get(int(t),'')==p for t,p in zip(np.floor(qq.t_start_s),qq.camera_path_id)]]
            qq=qq.iloc[::max(1,int(round(1/coverage)))];HH,qq=observation_operator(qq,xy,ts,geo);ideal=HH@target[:,:,2:4].reshape(-1,2);rng=np.random.default_rng(config()['seed']);clipnames,clipidx=np.unique(qq.clip_id,return_inverse=True);shared=rng.normal(0,.02,(len(clipnames),2));obs=ideal+rng.normal(0,noise,ideal.shape)+shared[clipidx];qq[['u_surface_m_s','v_surface_m_s']]=obs
            m=copy.deepcopy(model);m['bias']=[0,0];m['bins']=[dict(lo=0,hi=1.01,n=len(qq),variance=[noise**2]*2)];m['shared_variance']=[.02**2]*2;bb=bg.copy();bb[:,:,2:4]=target[:,:,2:4]+bfactor*(bg[:,:,2:4]-target[:,:,2:4]);wet=target[:,:,0]>.001
            methods=['residual','topology_fusion','no_reliability','no_time_support','no_topology'] if label=='BASE' else ['topology_fusion']
            preds={};baseline=np.linalg.norm(bb[:,:,2:4]-target[:,:,2:4],axis=-1)
            for method in methods:
                hi,qi=observation_operator(qq,xy,ts,geo,topology=method!='no_topology',interval=method!='no_time_support');pred,diag=solve(hi,qi,bb,xy,ts,geo,m,method);preds[method]=pred;err=np.linalg.norm(pred-target[:,:,2:4],axis=-1);covered=np.asarray(hi.sum(0)).reshape(wet.shape)>0;unobserved=wet&~covered
                rows.append(dict(case=case,variant=label,method=method,mode='ORACLE_OPERATOR_CAPACITY',n_observations=len(qi),noise_sd_m_s=noise,coverage_factor=coverage,path=path,background_error_factor=bfactor,EPE_m_s=err[wet].mean(),background_EPE_m_s=baseline[wet].mean(),gain_fraction=1-err[wet].mean()/baseline[wet].mean(),unobserved_EPE_m_s=err[unobserved].mean(),unobserved_background_EPE_m_s=baseline[unobserved].mean(),observed_state_fraction=covered.mean(),cg_ok=all(a['cg_info']==0 for a in diag),claim='capacity under known synthetic noise, not demonstrated field-mobile gain'))
            np.savez_compressed(OUT/f'experiments/mobile_sensing/{case}_{label}.npz',target=target[:,:,2:4],wet_evaluation_only=wet,background=bb[:,:,2:4],xy=xy,times=ts,**preds);table(OUT/f'experiments/mobile_sensing/{case}_{label}_input.parquet',qq)
            print('CAPACITY',case,label,rows[-1]['gain_fraction'],flush=True)
    table(OUT/'tables/mobile_capacity_metrics.csv',rows)
if __name__=='__main__':run()
