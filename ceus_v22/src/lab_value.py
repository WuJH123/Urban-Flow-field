from .common import *
from .value_core import geometry_cache,predict
from scipy.spatial import cKDTree
from shapely.geometry import Polygon,LineString
def run():
 model=json.loads((OUT/'configs/frozen_value_model.json').read_text(encoding='utf8'));model['spatial_length_m']=.2;model['time_length_s']=1e12;models=json.loads((V2/'configs/liege_model_inputs.json').read_text(encoding='utf8'))['models'];rows=[]
 for layout in models:
  name=layout['layout'];z=load(OLD/f'experiments/liege_fusion/{name}_spatial_block_unit.npz');xy=z['xy'];ref=z['reference'];bg=z['background'];test=z['test_mask'];domain=Polygon(layout['boundary'],layout['holes']);geometry=geometry_cache(xy,domain,.2);dist=cKDTree(xy[test]).query(xy)[0];eligible=np.flatnonzero(~test&(dist>.04));path=eligible[(abs(xy[eligible,0]-.7)<.12)|(abs(xy[eligible,1]-.7)<.12)];rng=np.random.default_rng(2203);strategies={'uniform':rng.permutation(eligible),'fixed':eligible[np.argsort(np.linalg.norm(xy[eligible]-[.7,.7],axis=1))],'path':path};n=min(60,min(len(v) for v in strategies.values()));h=load(V2/f'experiments/hydrodynamics/liege/{name}_n0.012_dx0.08.npz');vv=h['values'][h['times']>=50].mean(0);uv=vv[:,1:3]/np.maximum(vv[:,0,None],.0001);_,idx=cKDTree(h['xy']).query(xy);other=uv[idx];alphas=json.loads((OLD/'configs/frozen_real_fusion.json').read_text(encoding='utf8'))['alpha_values']
  for aname,alpha in alphas:
   background=np.repeat((bg*alpha)[None],2,axis=0);ensemble=np.stack([background,np.repeat((other*alpha)[None],2,axis=0)]);weights=np.repeat((z['area']*test)[None],2,axis=0)/2;target=np.repeat(ref[None],2,axis=0);be,bm=errors(background,target,weights)
   for strategy,ids0 in strategies.items():
    ids=ids0[np.linspace(0,len(ids0)-1,n).astype(int)] if strategy=='path' else ids0[:n];q=pd.DataFrame(dict(node_id=ids,t_start_s=np.zeros(n),t_end_s=np.ones(n),clip_id=['unresolved_source_view']*n,correlation=np.ones(n),u_surface_m_s=ref[ids,0],v_surface_m_s=ref[ids,1]));preds={};scores=[];key=f'lab_{name}_{aname}_{strategy}'
    for method in ['V0','V1','V2']:
     p,score=predict(background,ensemble,xy,np.array([0.,1.]),q,weights,geometry,model,method,reference_kind='source_visual');e,m=errors(p,target,weights);preds[method]=p;rows.append(dict(facility='LIEGE',history=name,kind='steady',alpha_case=aname,strategy=strategy,method=method,n_observations=n,EPE=e,background_EPE=be,gain=1-e/be,realized_value_m2_s2=(bm-m)/2,**score,array_file='experiments/value/'+key+'.npz',status='EVALUATED',coordinate_scope='CE unresolved; include/exclude separately' if name=='CE' else 'source mapped',support='Logical steady support coordinate0..1, not seconds; no new time-resolved laboratory field'))
    save_sample('value/'+key+'.npz',background=background,ensemble=ensemble,reference=target,weights=weights,xy=xy,logical_support=np.array([0.,1.]),obs_y=ref[ids],obs_nodes=ids,obs_start=np.zeros(n),obs_end=np.ones(n),obs_clip=np.array(['unresolved_source_view']*n),obs_correlation=np.ones(n),**preds)
  print('LAB_VALUE',name,flush=True)
 table(OUT/'tables/lab_predictive_observation_value.csv',rows)
if __name__=='__main__':run()
