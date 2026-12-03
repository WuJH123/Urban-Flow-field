from .common import *
from .value_core import geometry_cache,integrated_sample,predict
from scipy.spatial import cKDTree
from shapely.geometry import Polygon,LineString

def field_at(z,xy,times,domain=None):
 # Fixed geographic target positions shared by all meshes; no reference-based selection.
 dist,ids=cKDTree(z['xy']).query(xy,k=8);w=1/np.maximum(dist,.02)**2
 if domain is not None:
  allowed=np.array([[domain.covers(LineString([p,z['xy'][i]])) for i in jj] for p,jj in zip(xy,ids)]);w*=allowed
 if np.any(w.sum(1)==0):raise ValueError('No same-fluid model support for a fixed geographic target')
 v=np.sum(z['values'][:,ids,:]*w[None,:,:,None],axis=2)/w.sum(1)[None,:,None];out=np.empty((len(times),len(xy),v.shape[-1]))
 for j in range(len(xy)):
  for c in range(v.shape[-1]):out[:,j,c]=np.interp(times,z['times'],v[:,j,c])
 return out

def context(history,kind,dx=3):
 root=OUT/'experiments/city/transient';b=load(root/f'{history}_{kind}_m0_dx{dx:g}_dt1_cfl0.9.npz');coarse=load(root/f'{history}_{kind}_m0_dx3_dt1_cfl0.9.npz');geo=json.loads((root/('modified_geometry.json' if history=='H11' else 'domain_geometry.json')).read_text(encoding='utf8'));dom=Polygon(geo['boundary'],geo['holes']);ids=np.arange(len(coarse['xy']))[::max(1,int(np.ceil(len(coarse['xy'])/60)))];xy=coarse['xy'][ids];keep=np.array([dom.contains(__import__('shapely').geometry.Point(p)) for p in xy]);xy=xy[keep];area=coarse['area'][ids][keep];ts=np.arange(0.,181.,2.);bg=field_at(b,xy,ts,dom);ens=np.stack([field_at(load(root/f'{history}_{kind}_m{j}_dx3_dt1_cfl0.9.npz'),xy,ts,dom)[:,:,2:4] for j in [0,1,2]]);tw=np.full(len(ts),2.);tw[[0,-1]]=1.;support_bg=field_at(coarse,xy,ts,dom) if dx!=3 else bg;weights=tw[:,None]*area[None]*(support_bg[:,:,0]>.002);return xy,ts,bg,ens,weights,dom

def observations(xy,times,bg,dom,strategy,revisit,budget,quality,dev,seed=2203):
 rng=np.random.default_rng(seed);records=[];times_obs=np.arange(8.,169.,revisit)
 for k,t in enumerate(times_obs):
  anchor=np.array([30.,30.]) if strategy=='fixed' else np.array([15+45*k/max(1,len(times_obs)-1),30.]) if strategy=='moving' else np.array([20 if k%2 else 55,25 if k%3 else 40]);dist=np.linalg.norm(xy-anchor,axis=1);anchor=xy[np.argmin(dist)];pool=np.argsort(dist)[:min(40,len(xy))]
  clip=dev[dev.clip_id==rng.choice(dev.clip_id.unique())];offset=int(rng.integers(max(1,len(clip)-len(pool)*6)))
  for sub in range(6):
   tt=t+.3*sub
   for ii,node in enumerate(pool):
    dd=clip.iloc[(offset+sub*len(pool)+ii)%len(clip)];j=int(np.searchsorted(times,tt));visible=dom.covers(LineString([anchor,xy[node]]));good=visible and bg[j,node,0]>.002 and dd.correlation>=.6
    records.append(dict(node_id=int(node),t_start_s=tt,t_end_s=tt+.25,clip_id=f'{strategy}_{k}',correlation=float(dd.correlation),accepted=good,err_u=float(dd.u_surface_m_s-dd.reference_u),err_v=float(dd.v_surface_m_s-dd.reference_v)))
 allq=pd.DataFrame(records);positions=np.linspace(0,len(allq)-1,min(120,len(allq))).astype(int)
 if budget=='attempts':q=allq.iloc[positions].copy();attempts=len(q);q=q[q.accepted].copy()
 else:
  q=allq[allq.accepted];attempts=len(allq)
  if len(q):q=q.iloc[np.linspace(0,len(q)-1,min(120,len(q))).astype(int)].copy()
 q=q.reset_index(drop=True)
 if quality=='ideal':q[['err_u','err_v']]=0.
 return q,attempts

def run(independent=False,grid=False):
 init();model=json.loads((OUT/'configs/frozen_value_model.json').read_text(encoding='utf8'));dev=pd.read_parquet(OLD/'experiments/attribution/development_residuals.parquet');dev=dev[dev.tier=='O5'];rows=[];ages=[]
 histories=['H10','H11'] if independent else ['H08','H09'] if grid else ['H06','H07','H08','H09']
 for history in histories:
  for kind in (['roughness'] if grid else ['amplitude','delay','roughness']):
   for dx in ([3,1.5,1] if grid else [3]):
    xy,ts,bg,ens,weights,dom=context(history,kind,dx);geometry=geometry_cache(xy,dom,model['spatial_length_m']);root=OUT/'experiments/city/transient';h=load(root/f'{history}_ref_dx{dx:g}_dt1_cfl0.9.npz');target=field_at(h,xy,ts,dom);base_e,base_m=errors(bg[:,:,2:4],target[:,:,2:4],weights);scenarios=[(s,r,b,q) for s in ['fixed','moving','multipath'] for r in ([24] if grid else [8,24,48]) for b in (['effective'] if grid else ['effective','attempts']) for q in (['ideal'] if grid else ['ideal','empirical'])]
    planning_bg=field_at(load(root/f'{history}_{kind}_m0_dx3_dt1_cfl0.9.npz'),xy,ts,dom) if grid else bg
    planned={(st,rv,bu):observations(xy,ts,planning_bg,dom,st,rv,bu,'empirical',dev) for st in ['fixed','moving','multipath'] for rv in sorted({r for _,r,_,_ in scenarios}) for bu in sorted({b for _,_,b,_ in scenarios})}
    for rv in sorted({r for _,r,_,_ in scenarios}):
     if ('fixed',rv,'effective') in planned:
      matched=min(len(planned[(st,rv,'effective')][0]) for st in ['fixed','moving','multipath'])
      for st in ['fixed','moving','multipath']:
       qq,aa=planned[(st,rv,'effective')];planned[(st,rv,'effective')]=(qq.iloc[np.linspace(0,len(qq)-1,matched).astype(int)] if matched else qq.iloc[:0],aa)
    for strategy,revisit,budget,quality in scenarios:
     q,attempts=planned[(strategy,revisit,budget)];q=q.copy()
     if quality=='ideal':q[['err_u','err_v']]=0.
     if len(q)<2:
      rows.append(dict(history=history,kind=kind,dx=dx,strategy=strategy,revisit_s=revisit,budget=budget,quality=quality,status='NO_USABLE_OBSERVATIONS',n_observations=len(q),attempts=attempts));continue
     y=integrated_sample(target[:,:,2:4],ts,q.t_start_s.to_numpy(),q.t_end_s.to_numpy(),q.node_id.to_numpy(int))+q[['err_u','err_v']].to_numpy();observable=q[['node_id','t_start_s','t_end_s','clip_id','correlation']].copy();observable[['u_surface_m_s','v_surface_m_s']]=y;preds={};key=f'{history}_{kind}_dx{dx:g}_{strategy}_r{revisit}_{budget}_{quality}';values=[]
     for method in ['V0','V1','V2']:
      p,score=predict(bg[:,:,2:4],ens,xy,ts,observable,weights,geometry,model,method);e,m=errors(p,target[:,:,2:4],weights);preds[method]=p;rows.append(dict(history=history,kind=kind,dx=dx,strategy=strategy,revisit_s=revisit,budget=budget,quality=quality,method=method,status='EVALUATED',n_observations=len(q),attempts=attempts,**score,realized_value_m2_s2=(base_m-m)/2,EPE=e,background_EPE=base_e,gain=1-e/base_e,reference_class='C controlled numerical',inference_scope='background wet target support; dry numerical velocity convention explicit; no reference wet input',array_file='experiments/value/'+key+'.npz'));values.append(score['predicted_value_m2_s2'])
     save_sample('value/'+key+'.npz',background=bg[:,:,2:4],ensemble=ens,reference=target[:,:,2:4],reference_depth=target[:,:,0],weights=weights,xy=xy,times=ts,obs_y=y,obs_nodes=q.node_id.to_numpy(),obs_start=q.t_start_s.to_numpy(),obs_end=q.t_end_s.to_numpy(),obs_clip=q.clip_id.to_numpy(str),obs_correlation=q.correlation.to_numpy(),predicted_values=values,**preds)
     # Causal observation age is measured from availability, including unobserved supports.
     for t in [60.,100.,140.,180.]:
      avail=q[q.t_end_s<=t];last=np.full(len(xy),np.nan)
      for j in range(len(xy)):
       ids=avail.node_id.to_numpy(int);gd=geometry['geodesic'][j,ids] if len(ids) else np.array([]);near=avail.loc[gd<=8.]
       if len(near):last[j]=near.t_end_s.max()
      j=int(t/2);du=np.linalg.norm(bg[min(j+1,len(ts)-1),:,2:4]-bg[max(j-1,0),:,2:4],axis=1)/max(ts[min(j+1,len(ts)-1)]-ts[max(j-1,0)],1);speed=np.linalg.norm(bg[j,:,2:4],axis=1);tau=np.divide(speed,np.maximum(du,1e-4),out=np.full_like(speed,np.nan),where=(bg[j,:,0]>.002)&(speed>1e-8));age=t-last;ages.append(dict(history=history,kind=kind,dx=dx,strategy=strategy,revisit_s=revisit,budget=budget,quality=quality,t_s=t,unobserved_fraction=np.mean(~np.isfinite(last)),median_age_s=np.nanmedian(age) if np.isfinite(age).any() else None,median_age_over_flow_scale=np.nanmedian(age/tau) if np.isfinite(age).any() else None,coverage=np.unique(q.node_id).size/len(xy),scope='causal availability and8m hydraulic-neighbourhood; background flow-scale proxy, no vehicle access claim'))
    print('VALUE',history,kind,dx,flush=True)
 name='grid_value_metrics' if grid else 'final_independent_validation' if independent else 'predictive_observation_value';table(OUT/f'tables/{name}.csv',rows);table(OUT/f'tables/{name}_age.csv',ages)
 if not independent and not grid:table(OUT/'tables/mobile_static_factorial_comparison.csv',rows);table(OUT/'tables/observation_age_response.csv',ages)

if __name__=='__main__':run()
