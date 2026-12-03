"""Frozen spatial/time exclusion diagnostics, explicitly exposed after primary test."""
from .common import *
from .fusion import map_geometry,state,observation_operator,solve,interpolation
from scipy import sparse

def run():
    geo=map_geometry();model=json.loads((OUT/'configs/frozen_fusion_model.json').read_text(encoding='utf8'));rows=[];root=OUT/'experiments/hydrodynamics/city/transient'
    dump(OUT/'configs/spatial_temporal_exclusion_protocol.json',dict(status='EXPOSED_POST_PRIMARY_DIAGNOSTIC',spatial_block='x>=40m,y>=25m in fixed local domain',temporal_block='70<=t<=100s',removal='remove observation if any positive operator weight touches excluded state support',training='parameters remain C_H04 only',evaluation='independent numerical reference, target already exposed by primary whole-domain test; no new blind claim'))
    for case in ['CEUS_H06','CEUS_H07']:
        h=load(root/f'{case}_dx3_dt1_cfl0.9.npz');b=load(root/f'{case}_BG_dx3_dt1_cfl0.9.npz');xy,ts,target,bg,ids=state(h,b);obs=pd.read_parquet(OUT/f'experiments/fusion/{case}_ALL_input.parquet');H,q=observation_operator(obs,xy,ts,geo)
        for task in ['SPATIAL_BLOCK','TEMPORAL_BLOCK']:
            mask=np.broadcast_to(((xy[:,0]>=40)&(xy[:,1]>=25))[None],target.shape[:2]).copy() if task=='SPATIAL_BLOCK' else np.broadcast_to(((ts>=70)&(ts<=100))[:,None],target.shape[:2]).copy();touch=np.asarray(H[:,mask.ravel()].sum(1)).ravel()>0;train=q.loc[~touch].reset_index(drop=True);HH,train=observation_operator(train,xy,ts,geo);assert not np.any(np.asarray(HH[:,mask.ravel()].sum(1)).ravel()>0)
            reference=target[:,:,2:4];evaluation=mask&(target[:,:,0]>.001);predictions={};base=np.linalg.norm(bg[:,:,2:4]-reference,axis=-1)
            for method in ['background','nearest','idw','stidw','rbf','gp','topology_fusion']:
                if method=='background':pred=bg[:,:,2:4]
                elif method=='topology_fusion':pred,_=solve(HH,train,bg,xy,ts,geo,model,method)
                else:pred=interpolation(train,xy,ts,method)
                err=np.linalg.norm(pred-reference,axis=-1);predictions[method]=pred;rows.append(dict(case=case,task=task,method=method,n_input=len(train),n_removed=int(touch.sum()),n_test=int(evaluation.sum()),EPE_m_s=err[evaluation].mean(),background_EPE_m_s=base[evaluation].mean(),gain_fraction=1-err[evaluation].mean()/base[evaluation].mean(),test_support_consumed_by_H=False,status='EXPOSED_DIAGNOSTIC_NOT_NEW_BLIND'))
            table(OUT/f'experiments/fusion/{case}_{task}_input.parquet',train);sparse.save_npz(OUT/f'experiments/fusion/{case}_{task}_H_train.npz',HH);np.savez_compressed(OUT/f'experiments/fusion/{case}_{task}_holdout.npz',xy=xy,times=ts,reference=reference,test_mask=evaluation,excluded_support=mask,**predictions)
    table(OUT/'tables/spatial_temporal_holdout_metrics.csv',rows)
    # Distinguish ignoring timestamps from merely snapping an interval to a point.
    asyncrows=[]
    for case in ['CEUS_H06','CEUS_H07']:
        h=load(root/f'{case}_dx3_dt1_cfl0.9.npz');b=load(root/f'{case}_BG_dx3_dt1_cfl0.9.npz');xy,ts,target,bg,ids=state(h,b);q=pd.read_parquet(OUT/f'experiments/mobile_sensing/{case}_BASE_input.parquet');m=json.loads(json.dumps(model));m['bias']=[0,0];m['bins']=[dict(lo=0,hi=1.01,variance=[.05**2]*2)];m['shared_variance']=[.02**2]*2
        for mode in ['TRUE_INTERVAL','POINT_SNAPPING','SYNCHRONOUS_COLLAPSE']:
            qq=q.copy()
            if mode=='SYNCHRONOUS_COLLAPSE':mid=float(qq.time_s.median());duration=qq.t_end_s-qq.t_start_s;qq['time_s']=mid;qq['t_start_s']=mid-duration/2;qq['t_end_s']=mid+duration/2
            HH,qq=observation_operator(qq,xy,ts,geo,interval=mode!='POINT_SNAPPING');pred,_=solve(HH,qq,bg,xy,ts,geo,m,'topology_fusion');wet=target[:,:,0]>.001;e=np.linalg.norm(pred-target[:,:,2:4],axis=-1);base=np.linalg.norm(bg[:,:,2:4]-target[:,:,2:4],axis=-1);asyncrows.append(dict(case=case,time_operator=mode,EPE_m_s=e[wet].mean(),gain_fraction=1-e[wet].mean()/base[wet].mean(),scope='post-primary known-noise oracle capacity; not image gain'));np.savez_compressed(OUT/f'experiments/fusion/{case}_time_{mode}.npz',prediction=pred,reference=target[:,:,2:4],wet_evaluation=wet)
    table(OUT/'tables/asynchronous_support_ablation.csv',asyncrows)
if __name__=='__main__':run()
