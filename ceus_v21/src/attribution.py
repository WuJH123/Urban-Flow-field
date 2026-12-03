from .common import *
from ceus_v2.src.fusion import observation_operator,graph_precision,map_geometry,state
from scipy import sparse
from scipy.sparse.linalg import cg,LinearOperator
from scipy.spatial import cKDTree
def solve_detailed(H,o,bg,xy,ts,model,shared=True,regularize=True):
 n=len(xy)*len(ts);b=bg[:,:,2:4].reshape(n,2);y=o[['u_surface_m_s','v_surface_m_s']].to_numpy();innovation=y-H@b-np.asarray(model['bias']);variance=np.ones_like(y)
 for bn in model['bins']:variance[(o.correlation>=bn['lo'])&(o.correlation<bn['hi'])]=bn['variance']
 L,_=graph_precision(xy,ts,map_geometry());P=(sparse.eye(n)+(.1 if regularize else 0)*L)/model['background_variance'];groups,ids=np.unique(o.clip_id,return_inverse=True);Z=sparse.csr_matrix((np.ones(len(ids)),(np.arange(len(ids)),ids)),shape=(len(ids),len(groups)));A=sparse.hstack([H,Z],format='csr');pred=[];details=[]
 for c in range(2):
  r=1/np.maximum(variance[:,c],1e-8);cv=model['shared_variance'][c] if shared else 1e-12;prior=sparse.block_diag([P,sparse.eye(len(groups))/max(cv,1e-12)],format='csr');Q=prior+A.T@sparse.diags(r)@A;rhs=A.T@(r*innovation[:,c]);diag=Q.diagonal();sol,info=cg(Q,rhs,M=LinearOperator(Q.shape,matvec=lambda x:x/diag),rtol=1e-7,maxiter=1500);delta=sol[:n];latent=sol[n:];res=innovation[:,c]-A@sol;pred.append(b[:,c]+delta);details.append(dict(component=c,cg_info=int(info),normal_relative_residual=np.linalg.norm(Q@sol-rhs)/max(np.linalg.norm(rhs),1e-20),innovation_RMS=np.sqrt(np.mean(innovation[:,c]**2)),R_mean=float(variance[:,c].mean()),B_variance=model['background_variance'],R_over_B=float(variance[:,c].mean()/model['background_variance']),state_update_RMS=np.sqrt(np.mean(delta**2)),observation_projected_update_RMS=np.sqrt(np.mean((H@delta)**2)),shared_latent_RMS=np.sqrt(np.mean(latent**2)),prior_term=float(delta@(P@delta)),shared_term=float(np.sum(latent**2)/max(cv,1e-12)),observation_term=float(np.sum(r*res**2)),innovation_directional_influence=np.linalg.norm(H@delta)/max(np.linalg.norm(innovation[:,c]),1e-20)))
 return np.stack(pred,-1).reshape(len(ts),len(xy),2),details
def tiers(case,base,hyd,bghyd):
 from scripts.city_production_v11 import motion as mo
 mo.OUT=base;scene=mo.Scene(hyd);bgscene=mo.Scene(bghyd);rows=[]
 for folder in sorted((base/'motion').glob(case+'_*')):
  if not (folder/'image_estimates.npz').exists():continue
  r=load(folder/'reference.npz');e=load(folder/'image_estimates.npz');ev=load(folder/'evaluation_arrays.npz');op=OLD/'experiments/mobile_sensing/operational_proxy'/folder.name/'evaluation_arrays.npz';opdata=load(op) if op.exists() else ev;oparr=opdata['AUTO_MAP_POSE'];grid=e['grid'];data={}
  for i,dt in enumerate(np.diff(r['times'])):
   truepoint=r['grid_world_xyz'][i];displacement=e['flow'][i];ideal_world=truepoint.copy();ideal_world[:,:2]+=r['grid_material_velocity'][i]*dt;ideal_world[:,2]=scene.values(ideal_world[:,:2],r['times'][i+1])[:,1];ideal_uv,_=mo.project(ideal_world,r['R'][i+1],r['t'][i+1]);idealflow=ideal_uv-grid
   variants={'O0':(None,None,False,False),'O1':(displacement,'true',False,False),'O2':(displacement,'estimated',False,False),'O3':(displacement,'estimated',True,False),'X_truepose_bg':(displacement,'true',True,False),'X_idealmotion_estpose':(idealflow,'estimated',False,False),'X_idealmotion_bg':(idealflow,'estimated',True,False)}
   values={};positions={}
   for tier,(flow,pose,use_bg,_) in variants.items():
    if tier=='O0':values[tier]=r['grid_material_velocity'][i];positions[tier]=truepoint[:,:2];continue
    ar,at,br,bt=(r['R'][i],r['t'][i],r['R'][i+1],r['t'][i+1]) if pose=='true' else (e['estimated_R'][i],e['estimated_t'][i],e['estimated_R'][i+1],e['estimated_t'][i+1]);s=bgscene if use_bg else scene
    if all(np.isfinite(x).all() for x in [ar,at,br,bt]):
     a,_,ga=s.intersect(grid,ar,at,r['times'][i]);b,_,gb=s.intersect(grid+flow,br,bt,r['times'][i+1]);v=(b[:,:2]-a[:,:2])/dt;v[~(ga&gb)]=np.nan
    else:a=np.full((len(grid),3),np.nan);v=np.full((len(grid),2),np.nan)
    values[tier]=v;positions[tier]=a[:,:2]
   values['O5']=oparr[i];positions['O5']=opdata['estimated_xy'][i]
   common=r['grid_visible_pair'][i].copy()
   for v in values.values():common&=np.isfinite(v).all(1)
   for tier,v in values.items():
    native=r['grid_visible_pair'][i]&np.isfinite(v).all(1)
    for j in np.flatnonzero(native):rows.append(dict(case=case,clip_id=folder.name,tier=tier,pair_index=i,sample_index=j,common=bool(common[j]),world_x_m=positions[tier][j,0],world_y_m=positions[tier][j,1],true_x_m=truepoint[j,0],true_y_m=truepoint[j,1],t_start_s=r['times'][i],t_end_s=r['times'][i+1],time_s=r['times'][i:i+2].mean(),u_surface_m_s=v[j,0],v_surface_m_s=v[j,1],reference_u=r['grid_material_velocity'][i,j,0],reference_v=r['grid_material_velocity'][i,j,1],correlation=float(e['correlation'][i,j])))
 d=pd.DataFrame(rows);d['query_id']=d.clip_id+':'+d.pair_index.astype(str)+':'+d.sample_index.astype(str);return d
def run():
 init();devhyd=load(V11/'transient/C_H04_dx3_dt1_cfl0.9.npz');devbg=load(V11/'transient/C_H04_BG_dx3_dt1_cfl0.9.npz');dev=tiers('C_H04',V11,devhyd,devbg);table(OUT/'experiments/attribution/development_residuals.parquet',dev);models={};original=json.loads((OLD/'configs/frozen_fusion_model.json').read_text(encoding='utf8'));corr=[]
 for tier,g in dev.groupby('tier'):
  err=g[['u_surface_m_s','v_surface_m_s']].to_numpy()-g[['reference_u','reference_v']].to_numpy();bias=np.median(err,axis=0);v=np.mean((err-bias)**2,axis=0);means=g.assign(eu=err[:,0],ev=err[:,1]).groupby('clip_id')[['eu','ev']].mean().to_numpy();sv=np.var(means,axis=0);models[tier]=dict(original,bias=bias,bins=[dict(lo=0,hi=1.01,variance=np.maximum(v,1e-6))],shared_variance=np.maximum(sv,1e-6));corr.append(dict(tier=tier,development='C_H04 only',n=len(err),bias_u=bias[0],bias_v=bias[1],MSE_u=np.mean(err[:,0]**2),MSE_v=np.mean(err[:,1]**2),UV_error_correlation=np.corrcoef(err.T)[0,1] if np.std(err)>0 else None,clip_mean_variance_u=sv[0],clip_mean_variance_v=sv[1]))
 dump(OUT/'configs/tier_error_models.json',models);table(OUT/'tables/development_error_structure.csv',corr);structure=[]
 for tier,g in dev.groupby('tier'):
  g=g.copy();g['eu']=g.u_surface_m_s-g.reference_u;g['ev']=g.v_surface_m_s-g.reference_v;g=g.sort_values(['clip_id','sample_index','pair_index']);lag=g.groupby(['clip_id','sample_index'])[['eu','ev']].shift(1)
  for component in ['eu','ev']:
   m=np.isfinite(lag[component])&np.isfinite(g[component]);structure.append(dict(tier=tier,component=component,image_grid_lag1_correlation=np.corrcoef(g.loc[m,component],lag.loc[m,component])[0,1] if m.sum()>2 and g.loc[m,component].std()>1e-12 else None,scope='development image-grid temporal lag, moving query positions; not fixed-world turbulence correlation',n_pairs=int(m.sum())))
 table(OUT/'tables/development_temporal_error_correlation.csv',structure);rows=[];diagnostics=[];theory=[]
 for case in ['CEUS_H06','CEUS_H07']:
  root=OLD/'experiments/hydrodynamics/city';hyd=load(root/'transient'/f'{case}_dx3_dt1_cfl0.9.npz');bgf=load(root/'transient'/f'{case}_BG_dx3_dt1_cfl0.9.npz');d=tiers(case,root,hyd,bgf);q0=d[d.tier=='O3']
  for label in ['O4_POINT','O4_SYNC']:
   copy=q0.copy();copy['tier']=label;d=pd.concat([d,copy],ignore_index=True);models[label]=models['O3']
  table(OUT/f'experiments/attribution/{case}_observations.parquet',d);xy,ts,target,bg,inds=state(hyd,bgf);w=hyd['area'][inds];wet=target[:,:,0]>.001;weights=np.broadcast_to(w,wet.shape);base=np.average(np.linalg.norm(bg[:,:,2:4]-target[:,:,2:4],axis=-1)[wet],weights=weights[wet]);np.savez_compressed(OUT/f'experiments/attribution/{case}_target.npz',xy=xy,times=ts,reference=target[:,:,2:4],background=bg[:,:,2:4],wet=wet,weight=weights)
  common_ids=sorted(d.loc[d.common,'query_id'].unique());common_ids=common_ids[::max(1,int(np.ceil(len(common_ids)/400)))];eligible=set(common_ids)
  for _,gg in d[d.query_id.isin(common_ids)].groupby('tier'):
   _,qq=observation_operator(gg,xy,ts,map_geometry());eligible&=set(qq.query_id)
  for (tier,support),g in [( (tier,support),g[(g.common if support=='common' else np.ones(len(g),bool))]) for tier,g in d.groupby('tier') for support in ['common','native']]:
   g=g[g.query_id.isin(eligible)].copy() if support=='common' else g.iloc[::max(1,int(np.ceil(len(g)/400)))].copy()
   if len(g)<3:continue
   if tier=='O4_SYNC':g['source_t_start_s']=g.t_start_s;g['source_t_end_s']=g.t_end_s;mid=float(g.time_s.median());dt=g.t_end_s-g.t_start_s;g['t_start_s']=mid-dt/2;g['t_end_s']=mid+dt/2;g['time_s']=mid;g['operator_ablation']='FORCED_SYNCHRONIZATION_NOT_MEASUREMENT'
   H,q=observation_operator(g,xy,ts,map_geometry(),interval=tier!='O4_POINT');ref=q[['reference_u','reference_v']].to_numpy();obs=q[['u_surface_m_s','v_surface_m_s']].to_numpy();oberr=obs-ref;berr=H@bg[:,:,2:4].reshape(-1,2)-ref
   for treatment in ['frozen_v20','tier_development','no_shared','no_regularization'] if support=='common' else ['frozen_v20']:
    model=original if treatment=='frozen_v20' else models[tier];pred,diag=solve_detailed(H,q,bg,xy,ts,model,shared=treatment!='no_shared',regularize=treatment!='no_regularization');e=np.linalg.norm(pred-target[:,:,2:4],axis=-1);weighted=np.average(e[wet],weights=weights[wet]);r=dict(case=case,tier=tier,support=support,treatment=treatment,n_observations=len(q),observation_EPE=np.linalg.norm(oberr,axis=-1).mean(),background_at_support_EPE=np.linalg.norm(berr,axis=-1).mean(),Pi_e=np.sqrt(np.mean(oberr**2))/max(np.sqrt(np.mean(berr**2)),1e-12),fusion_EPE=weighted,background_EPE=base,gain=1-weighted/base,update_RMS=np.sqrt(np.mean((pred-bg[:,:,2:4])**2)),native_available_before_cap=len(d[d.tier==tier]),fixed_common_before_cap=len(d[(d.tier==tier)&d.common]));rows.append(r);diagnostics.extend(dict(case=case,tier=tier,support=support,treatment=treatment,**dd) for dd in diag);name=f'{case}_{tier}_{support}_{treatment}';np.savez_compressed(OUT/f'experiments/attribution/{name}.npz',prediction=pred);table(OUT/f'experiments/attribution/{name}_input.parquet',q)
   for component in range(2):
    eb=berr[:,component];eo=oberr[:,component];mb=np.mean(eb**2);mo=np.mean(eo**2);c=np.mean(eb*eo)
    for weight in [0,.01,.1,.5,1.]:
     direct=np.mean(((1-weight)*eb+weight*eo)**2);formula=(1-weight)**2*mb+weight**2*mo+2*weight*(1-weight)*c;theory.append(dict(case=case,tier=tier,support=support,component=component,w=weight,M_b=mb,M_o=mo,C=c,direct_M_a=direct,formula_M_a=formula,improved=direct<mb,scope='scalar linear diagnostic only'))
  print('ATTRIBUTION',case,len(d),flush=True)
 df=table(OUT/'tables/observation_error_attribution.csv',rows);table(OUT/'tables/oracle_to_operational_comparison.csv',df);table(OUT/'tables/error_interaction_analysis.csv',df[df.tier.str.startswith('X_')]);table(OUT/'tables/fusion_revision_ablation.csv',df[df.treatment!='frozen_v20']);dd=table(OUT/'tables/objective_term_diagnostics.csv',diagnostics);table(OUT/'tables/fusion_update_magnitude.csv',dd);table(OUT/'tables/observation_influence_diagnostics.csv',dd);table(OUT/'tables/scalar_error_correlation_identity.csv',theory)
if __name__=='__main__':run()
