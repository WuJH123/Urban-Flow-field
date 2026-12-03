from .common import *
from scipy import linalg
from scipy.spatial import cKDTree
from scipy.sparse.csgraph import shortest_path,connected_components
from shapely.geometry import Polygon,LineString,Point
from ceus_v21.src.kernels import covariances,predict

def identifiability():
 init();model=json.loads((OUT/'configs/frozen_value_model.json').read_text(encoding='utf8'));z=load(OLD/'experiments/liege_fusion/Ref_spatial_block_unit.npz');bg=z['background'];true=z['reference']-bg;n=min(60,len(bg));ids=np.linspace(0,len(bg)-1,n).astype(int);delta=true[ids];rows=[];rng=np.random.default_rng(2203)
 for case in ['A','B','C','D']:
  groups=4 if case=='D' else 1;H=np.tile(np.eye(n),(groups,1));Z=np.repeat(np.eye(groups),n,axis=0);state=delta.copy() if case!='A' else np.zeros_like(delta);betas=rng.normal(size=(groups,2))*np.sqrt(model['shared']) if case!='B' else np.zeros((groups,2));noise=rng.normal(size=(len(H),2))*.01;y=H@state+Z@betas+noise;design=np.c_[H,Z];rank=np.linalg.matrix_rank(design);s=linalg.svdvals(design);cond=np.inf if rank<design.shape[1] else s[0]/s[-1]
  for method in ['no_shared','free_shared','development_bias_prior','multi_clip_joint']:
   if method=='multi_clip_joint' and groups<2:continue
   sv=1e-10 if method=='no_shared' else 100. if method in ['free_shared','multi_clip_joint'] else float(np.mean(model['shared']));prior=np.diag(np.r_[np.full(n,1/.00256),np.full(groups,1/sv)]);R=.01**2;Q=design.T@design/R+prior;sol=linalg.solve(Q,design.T@y/R,assume_a='pos');cov=linalg.inv(Q);std=np.sqrt(np.diag(cov));corr=cov/std[:,None]/std[None];signal=float(np.sum(sol[:n]*state)/np.sum(state**2)) if np.any(state) else np.nan;file=save_sample(f'mechanism/{case}_{method}.npz',design=design,observation=y,reference_state_increment=state,reference_shared_bias=betas,estimated_state_increment=sol[:n],estimated_shared_bias=sol[n:],noise=noise,posterior_covariance=cov)
   rows.append(dict(case=case,method=method,design_rank=rank,design_columns=design.shape[1],identifiable_without_prior=rank==design.shape[1],condition_number=cond,posterior_max_state_bias_correlation=np.max(abs(corr[:n,n:])),signal_retention=signal,state_RMSE=np.sqrt(np.mean((sol[:n]-state)**2)),shared_bias_RMSE=np.sqrt(np.mean((sol[n:]-betas)**2)),measurement_bias_leakage_RMS=np.sqrt(np.mean(sol[:n]**2)) if case=='A' else None,prior_source='H04 empirical video-shared variance; not new independent geometry calibration',array_file=file))
 table(OUT/'tables/shared_bias_identifiability.csv',rows);table(OUT/'tables/signal_retention_metrics.csv',rows)

def topology():
 init();models=json.loads((V2/'configs/liege_model_inputs.json').read_text(encoding='utf8'))['models'];rows=[];indicators=[]
 for model in models:
  layout=model['layout'];dom=Polygon(model['boundary'],model['holes'])
  for task in ['spatial_block','whole_street','downstream','junction','path']:
   for alpha in ['unit','external_straight']:
    z=load(OLD/f'experiments/liege_fusion/{layout}_{task}_{alpha}.npz');xy=z['xy'];ids=z['observation_ids'];target=z['test_mask'];ref=z['reference'];bg=z['background'];K=covariances(xy,dom,.2);D=shortest_path(K['graph'],directed=False);eu=K['distance'][:,ids];ge=D[:,ids];emin=eu.min(1);gmin=ge.min(1);ratio=gmin/np.maximum(emin,1e-6);stratum=np.where(~np.isfinite(gmin),3,np.where(ratio>=1.75,2,np.where(ratio>=1.25,1,0)));A=K['graph'];_,labels=connected_components(A);reached=np.isin(labels,labels[ids]);width=np.array([2*dom.boundary.distance(Point(p)) for p in xy]);weights=np.exp(-eu/.2);direct=np.array([[dom.covers(LineString([a,b])) for b in xy[ids]] for a in xy]);delta=ref[ids]-bg[ids];wv=weights*direct;pathw=np.exp(-ge/.2);preds={'euclidean':z['reliability_update'],'barrier_only':bg+np.divide(wv@delta,(wv.sum(1)+.1)[:,None]),'hydraulic_path':bg+(pathw@delta)/(pathw.sum(1)+.1)[:,None],'joint':z['topology_fusion']};file=save_sample(f'mechanism/topology_{layout}_{task}_{alpha}.npz',xy=xy,reference=ref,background=bg,weights=z['area'],target_mask=target,stratum=stratum,observation_ids=ids,geodesic_ratio=ratio,local_inscribed_diameter=width,**preds)
    for group in [0,1,2,3]:
     m=target&(stratum==group)
     if not m.any():continue
     for method,p in preds.items():
      e,_=errors(p,ref,z['area']*m);b,_=errors(bg,ref,z['area']*m);rows.append(dict(layout=layout,task=task,alpha_case=alpha,stratum=group,n_targets=int(m.sum()),method=method,EPE=e,background_EPE=b,gain=1-e/b,array_file=file,group_definition='geodesic/euclidean nearest-input ratio:<1.25,1.25..1.75,>=1.75,unreachable',not_selected_by_test_error=True))
    if task=='spatial_block' and alpha=='unit':
     C=K['topology'][np.ix_(ids,ids)];effective_rank=float(np.trace(C)**2/np.sum(C*C));indicators.append(dict(layout=layout,n_inputs=len(ids),mean_blockage_ratio=np.mean(ratio[target&np.isfinite(ratio)]),reachable_reference_grid_area_within_04m=np.sum(np.any(ge<=.4,axis=1))*.0025,component_coverage=np.unique(labels[ids]).size/np.unique(labels).size,effective_covariance_rank=effective_rank,local_fluid_inscribed_diameter_m=np.median(width),definition='sampled reference-valid fluid graph and geometry; not vehicle graph or full city building coverage'))
  print('TOPOLOGY',layout,flush=True)
 table(OUT/'tables/hydraulic_topology_stratified_metrics.csv',rows);table(OUT/'tables/physical_spatial_indicators.csv',indicators)
if __name__=='__main__':identifiability();topology()
