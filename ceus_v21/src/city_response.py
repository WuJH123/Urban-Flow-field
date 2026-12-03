from .common import *
from .attribution import solve_detailed
from ceus_v2.src.fusion import state,observation_operator,map_geometry
def time_scale(values,times):
 a=np.mean(np.linalg.norm(values[:,:,2:4],axis=-1),axis=1);return float(np.std(a)/max(np.sqrt(np.mean((np.diff(a)/np.diff(times))**2)),1e-8))
def evaluate(case,hyd,bgfull,prefix='response',designs=None):
 xy,ts,target,bg,inds=state(hyd,bgfull);weights=np.broadcast_to(hyd['area'][inds],target.shape[:2]);wet=target[:,:,0]>.001;base=np.average(np.linalg.norm(bg[:,:,2:4]-target[:,:,2:4],axis=-1)[wet],weights=weights[wet]);model=json.loads((OLD/'configs/frozen_fusion_model.json').read_text(encoding='utf8'));dev=pd.read_parquet(OUT/'experiments/attribution/development_residuals.parquet');dev=dev[dev.tier=='O3'];errors=dev[['u_surface_m_s','v_surface_m_s']].to_numpy()-dev[['reference_u','reference_v']].to_numpy();rng=np.random.default_rng(20261203);tflow=time_scale(bg,ts);rows=[]
 designs=designs or [(strategy,revisit,noise,structure) for strategy in ['fixed','moving','multipath'] for revisit in [8,24,48] for noise,structure in [(0,'ideal'),(.5,'iid'),(1,'iid'),(1,'clip_block')]]
 for strategy,revisit,noise,structure in designs:
  ot=np.arange(10,170,revisit);records=[]
  for k,t in enumerate(ot):
   j=int(np.argmin(abs(ts-t)));valid=np.flatnonzero(bg[j,:,0]>.002);anchor=np.array([30.,30.]) if strategy=='fixed' else np.array([15.+45*k/max(1,len(ot)-1),30.]) if strategy=='moving' else np.array([20 if k%2 else 55,25 if k%3 else 40]);dist=np.linalg.norm(xy[valid]-anchor,axis=-1);pool=valid[np.argsort(dist)[:min(40,len(valid))]]
   for idx in pool:records.append(dict(clip_id=f'{strategy}_{k}',time_s=t+.125,t_start_s=t,t_end_s=t+.25,world_x_m=xy[idx,0],world_y_m=xy[idx,1],correlation=1.,u_surface_m_s=0.,v_surface_m_s=0.,node_id=int(idx)))
  q=pd.DataFrame(records);q=q.iloc[np.linspace(0,len(q)-1,min(120,len(q))).astype(int)].reset_index(drop=True);H,q=observation_operator(q,xy,ts,map_geometry());ideal=H@target[:,:,2:4].reshape(-1,2);background_at=H@bg[:,:,2:4].reshape(-1,2)
  if structure=='clip_block':
   start=int(rng.integers(max(1,len(errors)-len(q))));err=errors[start:start+len(q)]*noise
  else:err=rng.normal(size=ideal.shape)*np.sqrt(np.mean(errors**2,axis=0))*noise
  q[['u_surface_m_s','v_surface_m_s']]=ideal+err;working=dict(model);working['bias']=[0,0];working['bins']=[dict(lo=0,hi=1.01,variance=np.maximum(np.mean(errors**2,axis=0)*noise**2,1e-6).tolist())];working['shared_variance']=[1e-6,1e-6]
  pred,diagnostic=solve_detailed(H,q,bg,xy,ts,working);e=np.linalg.norm(pred-target[:,:,2:4],axis=-1);value=float(np.average(e[wet],weights=weights[wet]));unique=q[['node_id','t_start_s','t_end_s']].drop_duplicates();observed_area_duration=sum(hyd['area'][inds[int(r.node_id)]]*(r.t_end_s-r.t_start_s) for r in unique.itertuples());denom=float(np.sum(weights[wet])*2);pi=np.sqrt(np.mean(err**2))/max(np.sqrt(np.mean((background_at-ideal)**2)),1e-12);rows.append(dict(case=case,strategy=strategy,revisit_s=revisit,error_scale=noise,error_structure=structure,n_observations=len(q),vector_budget=120,EPE=value,background_EPE=base,gain=1-value/base,absolute_improvement=base-value,Pi_e=pi,Pi_e_status='REFERENCE_DIAGNOSTIC not inference input',Pi_t=revisit/tflow,T_flow_background_s=tflow,Pi_c=observed_area_duration/denom,coverage_definition='deduplicated conditional model-cell support × recorded interval / reference wet area-time',selection='background-wet nodes + controlled map FOV center; not measured vehicle accessibility',update_RMS=float(np.sqrt(np.mean((pred-bg[:,:,2:4])**2))),reference_wet_used_in_inference=False))
  key=f'{case}_{strategy}_r{revisit}_{structure}_{noise:g}';np.savez_compressed(OUT/f'experiments/gain_response/{prefix}_{key}.npz',reference=target[:,:,2:4],background=bg[:,:,2:4],prediction=pred,wet_evaluation=wet,weight=weights);table(OUT/f'experiments/gain_response/{prefix}_{key}_input.parquet',q)
 return rows
def run():
 rows=[]
 for case in ['CEUS_H06','CEUS_H07']:
  root=OLD/'experiments/hydrodynamics/city/transient';rows.extend(evaluate(case,load(root/f'{case}_dx3_dt1_cfl0.9.npz'),load(root/f'{case}_BG_dx3_dt1_cfl0.9.npz')));print('CITY_RESPONSE',case,flush=True)
 table(OUT/'tables/city_joint_gain_response.csv',rows)
if __name__=='__main__':run()
