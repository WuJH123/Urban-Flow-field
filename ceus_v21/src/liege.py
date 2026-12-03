from .common import *
from .kernels import *
import h5py
from shapely.geometry import Polygon,Point,LineString
METHODS=['background','idw','rbf','gp','residual_update','reliability_update','v2_topology','topology_fusion']
def dataset(model):
 name=model['layout'];p=ROOT/f'pilot_v02/sources/liege/Dataset 2/Dataset 2/Config_{name}.h5'
 with h5py.File(p) as f:g=f[next(iter(f))];vx=g['Vx'][:];vy=g['Vy'][:];speed=g['V'][:]
 origin=.2 if name=='CE' else .1;x=origin+np.arange(vx.shape[0])*.01;y=origin+np.arange(vx.shape[1])*.01;xx,yy=np.meshgrid(x,y,indexing='ij');stride=np.zeros(vx.shape,bool);stride[::5,::5]=True;domain=Polygon(model['boundary'],model['holes']);points=np.c_[xx.ravel(),yy.ravel()];inside=np.array([domain.contains(Point(p)) and domain.boundary.distance(Point(p))>=.012 for p in points]);mask=stride.ravel()&inside&np.isfinite(vx.ravel())&np.isfinite(vy.ravel())&(speed.ravel()!=0);xy=points[mask];ref=np.c_[vx.ravel()[mask],vy.ravel()[mask]]
 z=load(OLD/f'experiments/hydrodynamics/liege/{name}_n0.008_dx0.08.npz');v=z['values'][z['times']>=50].mean(0);depth=v[:,0];vel=np.divide(v[:,1:3],depth[:,None],out=np.full_like(v[:,1:3],np.nan),where=depth[:,None]>.0001);dist,ids=cKDTree(z['xy']).query(xy,k=8);bg=np.full_like(ref,np.nan)
 for i in range(len(xy)):
  good=np.array([domain.covers(LineString([xy[i],z['xy'][j]])) for j in ids[i]])&(dist[i]<.18)
  if good.any():w=1/np.maximum(dist[i,good],.005)**2;bg[i]=w@vel[ids[i,good]]/w.sum()
 good=np.isfinite(bg).all(1);xy,ref,bg=xy[good],ref[good],bg[good]
 table(OUT/f'experiments/liege_fusion/{name}_coordinate_registry.csv',[dict(layout=name,axis0='paper_x',axis1='paper_y',origin_x_m=origin,origin_y_m=origin,spacing_m=.01,shape=str(vx.shape),source='LSPIV-ParameterDescription.pdf FiguresS1-S3; HDF inlet-component check',CE_extent_conflict=name=='CE',zero_policy='source zeros ambiguous; excluded from reference, never treated as known water zero',time_support='steady mean; source video-specific durations55-75s; different viewpoints not synchronous',model_support='50..60s steady statistics')]);return xy,ref,bg,domain
def select(xy,task,seed=20261203):
 rng=np.random.default_rng(seed);n=len(xy)
 if task=='spatial_block':test=(xy[:,0]>1.3)&(xy[:,0]<1.9)&(xy[:,1]>.55)&(xy[:,1]<1.55);region=~test
 elif task=='whole_street':test=(xy[:,1]>1.27)&(xy[:,1]<1.49);region=~test
 elif task=='downstream':test=xy[:,0]>2.05;region=xy[:,0]<1.95
 elif task=='junction':test=(np.linalg.norm(xy-[.7,.7],axis=1)<.22);region=~test
 elif task=='path':test=xy[:,0]>1.4;region=(abs(xy[:,1]-.7)<.08)|(abs(xy[:,0]-.7)<.08)
 else:test=rng.random(n)>.2;region=~test
 if not test.any():return None,None
 dist=cKDTree(xy[test]).query(xy)[0];candidates=np.flatnonzero(region&~test&(dist>.04));ids=candidates[rng.permutation(len(candidates))[:min(60,len(candidates))]];return ids,test
def run():
 init();models=json.loads((OLD/'configs/liege_model_inputs.json').read_text(encoding='utf8'))['models'];datasets={m['layout']:dataset(m) for m in models};profile=pd.read_csv(OLD/'tables/fagour_profile_alpha.csv');straight=profile[profile.section.isin(['S1','S2'])].alpha_constant;alpha=float(straight.median());alphas=[('unit',1.),('external_straight',alpha),('external_p05',float(straight.quantile(.05))),('external_p95',float(straight.quantile(.95)))];x,r,b,dom=datasets['CO'];ids,test=select(x,'spatial_block');bvar=max(float(np.mean((b[ids]-r[ids])**2)),1e-5);dev=[]
 for ell in [.2,.4,.8]:
  K=covariances(x,dom,ell)
  for ratio in [.1,1,10]:
   p=predict('topology_fusion',x,b,r,ids,K,bvar,bvar*ratio);dev.append(dict(length=ell,ratio=ratio,EPE=metrics(p[test],r[test])['EPE']))
 chosen=min(dev,key=lambda v:v['EPE']);dump(OUT/'configs/frozen_real_fusion.json',dict(development='CO spatial block only',**chosen,background_variance=bvar,conditional_alpha=alpha,alpha_values=alphas,reference_uncertainty='unknown absolute accuracy; working R selected on development, not instrument precision',no_test_velocity_alpha_fit=True));table(OUT/'tables/liege_development_selection.csv',dev);rows=[];topology=[]
 for name,(xy,ref,bg,domain) in datasets.items():
  K=covariances(xy,domain,chosen['length']);A=K['graph'];nc,labels=connected_components(A);D=shortest_path(A,directed=False);topology.append(dict(layout=name,fluid_area_m2=domain.area,building_fraction=1-domain.area/Polygon(models[0]['boundary']).area,hydraulic_graph_nodes=len(xy),hydraulic_graph_edges=A.nnz//2,hydraulic_components=nc,mean_degree=A.nnz/len(xy),junction_node_fraction=float((np.diff(A.indptr)>=5).mean()),hydraulic_geodesic_mean_m=float(D[np.isfinite(D)].mean()),euclidean_mean_m=K['distance'].mean(),background_spatial_sd_m_s=np.std(np.linalg.norm(bg,axis=1)),road_vehicle_access_verified=False,graph_type='hydraulic support graph, not vehicle road graph'))
  for task in ['spatial_block','whole_street','downstream','junction','path','random_auxiliary']:
   ids,test=select(xy,task)
   if ids is None or len(ids)<3:continue
   area=np.full(len(xy),.05**2)
   for alabel,a in alphas:
    background=bg*a;preds={}
    for method in METHODS:
     pred=predict(method,xy,background,ref,ids,K,bvar,bvar*chosen['ratio']);preds[method]=pred;m=metrics(pred[test],ref[test],area[test]);base=metrics(background[test],ref[test],area[test])['EPE'];rows.append(dict(layout=name,task=task,alpha_case=alabel,alpha=a,method=method,split='development' if name=='CO' else 'fusion_layout_holdout_hydraulics_exposed',n_observations=len(ids),n_targets=int(test.sum()),**m,background_EPE=base,gain=1-m['EPE']/base,absolute_improvement=base-m['EPE'],minimum_support_separation_m=cKDTree(xy[test]).query(xy[ids])[0].min(),reference='B source steady LSPIV mean',surface_mapping='conditional sensitivity, not known local vertical structure'))
    np.savez_compressed(OUT/f'experiments/liege_fusion/{name}_{task}_{alabel}.npz',xy=xy,reference=ref,observation_ids=ids,test_mask=test,area=area,**preds)
   print('LIEGE_FUSION',name,task,len(ids),int(test.sum()),flush=True)
 table(OUT/'tables/liege_layout_fusion_metrics.csv',rows);df=pd.DataFrame(rows);table(OUT/'tables/liege_spatial_holdout_metrics.csv',df[df.task!='random_auxiliary']);table(OUT/'tables/liege_topology_ablation.csv',df[df.method.isin(['residual_update','topology_fusion','v2_topology'])]);table(OUT/'tables/liege_surface_velocity_sensitivity.csv',df[df.method.isin(['background','topology_fusion'])]);table(OUT/'tables/urban_topology_indicators.csv',topology)
if __name__=='__main__':run()
