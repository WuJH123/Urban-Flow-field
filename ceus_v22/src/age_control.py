"""Age-only causal counterfactual: same locations/count/quality, earlier measurement.
This is not a claim that a real vehicle follows a time-shifted feasible trajectory.
"""
from .common import *
from .city_experiments import context,field_at
from .value_core import geometry_cache,integrated_sample,predict
def run():
 model=json.loads((OUT/'configs/frozen_value_model.json').read_text(encoding='utf8'));rows=[]
 for history in ['H08','H09']:
  xy,ts,bg,ens,weights,dom=context(history,'roughness');h=load(OUT/f'experiments/city/transient/{history}_ref_dx3_dt1_cfl0.9.npz');ref=field_at(h,xy,ts,dom)[:,:,2:4];geo=geometry_cache(xy,dom,model['spatial_length_m'])
  for t in [80.,120.,160.]:
   mask=np.all(bg[[int((t-a)/2) for a in [0,8,24]],:,0]>.002,axis=0);eligible=np.flatnonzero(mask)
   if len(eligible)<3:continue
   n=min(30,len(eligible));now=int(t/2);w=np.zeros_like(weights[:now+1]);w[-1]=weights[now]
   for strategy,anchor in [('fixed',[30,30]),('moving',[15+45*t/180,30]),('multipath',[20 if int(t/24)%2 else 55,25 if int(t/24)%3 else 40])]:
    ids=eligible[np.argsort(np.linalg.norm(xy[eligible]-anchor,axis=1))[:n]]
    for age in [0.,8.,24.]:
     starts=np.full(n,t-age-.25);ends=starts+.25;y=integrated_sample(ref,ts,starts,ends,ids);q=pd.DataFrame(dict(node_id=ids,t_start_s=starts,t_end_s=ends,clip_id=['same_support_counterfactual']*n,correlation=np.ones(n),u_surface_m_s=y[:,0],v_surface_m_s=y[:,1]));preds={};be,bm=errors(bg[:now+1,:,2:4],ref[:now+1],w)
     for method in ['V1','V2']:
      p,score=predict(bg[:now+1,:,2:4],ens[:,:now+1],xy,ts[:now+1],q,w,geo,model,method);e,m=errors(p,ref[:now+1],w);preds[method]=p;key=f'age_{history}_{strategy}_t{t:g}_a{age:g}';rows.append(dict(history=history,strategy=strategy,target_time_s=t,age_s=age,n_observations=n,method=method,EPE=e,background_EPE=be,gain=1-e/be,realized_value_m2_s2=(bm-m)/2,**score,array_file='experiments/mechanism/'+key+'.npz',scope='same locations, count and ideal quality; only source support time changes; causal age-only numerical counterfactual'))
     save_sample('mechanism/'+key+'.npz',reference=ref[:now+1],background=bg[:now+1,:,2:4],weights=w,obs_y=y,obs_nodes=ids,obs_start=starts,obs_end=ends,target_time=t,**preds)
  print('AGE_CONTROL',history,flush=True)
 p=OUT/'tables/observation_age_response.csv'
 if p.exists() and not (OUT/'tables/observation_age_diagnostics.csv').exists():p.rename(OUT/'tables/observation_age_diagnostics.csv')
 table(p,rows)
if __name__=='__main__':run()
