"""Resource interventions using frozen Gaussian updates, not a value predictor."""
from .common import *
from scipy import linalg
from ceus_v22.src.value_core import geometry_cache,integrated_sample,sample

class Updater:
 """Frozen V1/V2 mean-update algebra; reuse gains only for identical supports/noise."""
 def __init__(self,z,dom,model=None):
  self.z=z;self.model=model or json.loads((V22/'configs/frozen_value_model.json').read_text(encoding='utf8'));self.geo=geometry_cache(z['xy'],dom,self.model['spatial_length_m']);self.cache={}
 def run(self,q,method='V2',source_visual=False,known_noise=False):
  z=self.z;m=self.model;b=z['background'];ens=z['ensemble'];ts=z['times'];nt,nx,_=b.shape
  if len(q)==0:return b.copy()
  fields=['node_id','t_start_s','t_end_s','clip_id','correlation']+(['noise_id','noise_sd','shared_group','bias_correction'] if known_noise else [])
  key=(method,source_visual,known_noise,hashlib.sha256(pd.util.hash_pandas_object(q[fields],index=False).values.tobytes()).hexdigest())
  if key not in self.cache:
   nodes=q.node_id.to_numpy(int);starts=q.t_start_s.to_numpy();ends=q.t_end_s.to_numpy();ot=(starts+ends)/2;n=len(q);idx=np.tile(np.arange(nx),nt);tt=np.repeat(ts,nx);kernel=self.geo['topology' if method=='V2' else 'euclidean'];Ks=kernel[idx[:,None],nodes]*np.exp(-abs(tt[:,None]-ot)/m['time_length_s']);Kss=kernel[nodes[:,None],nodes]*np.exp(-abs(ot[:,None]-ot)/m['time_length_s']);nom=(integrated_sample if method=='V2' else sample)(b,ts,starts,ends,nodes) if method=='V2' else sample(b,ts,ot,nodes);oe=integrated_sample(ens,ts,starts,ends,nodes) if method=='V2' else sample(ens,ts,ot,nodes);params=[]
   for c in [0,1]:
    dev=ens[:,:,:,c].reshape(len(ens),-1);anom=dev-dev.mean(0);oa=oe[:,:,c]-oe[:,:,c].mean(0);den=max(len(ens)-1,1);s=m['ensemble_shrinkage'];v=max(float(np.mean(anom**2)),1e-6);Bto=(1-s)*anom.T@oa/den+s*v*Ks;Bss=(1-s)*oa.T@oa/den+s*v*Kss
    if known_noise:
     sd=q.noise_sd.to_numpy();ni=q.noise_id.to_numpy();groups=q.shared_group.to_numpy();R=(ni[:,None]==ni)*sd[:,None]*sd[None];active=groups!='INDEPENDENT';R+=m['shared'][c]*(groups[:,None]==groups)*active[:,None]*active[None] if method=='V2' else 0.;bias=q.bias_correction.to_numpy()
    elif source_visual:R=np.eye(n)*.000256+.0000256*(q.clip_id.to_numpy()[:,None]==q.clip_id.to_numpy());bias=0.
    else:
     rv=np.full(n,m['variance'][c]);groups=q.clip_id.to_numpy()
     if method=='V2':
      for bn in m['bins']:rv[(q.correlation>=bn['lo'])&(q.correlation<bn['hi'])]=bn['variance'][c]
     R=np.diag(rv)+(m['shared'][c]*(groups[:,None]==groups) if method=='V2' else 0);bias=m['bias'][c] if method=='V2' else 0.
    K=linalg.solve(Bss+R+np.eye(n)*1e-8,Bto.T,assume_a='pos',check_finite=False).T;params.append((K,nom[:,c],bias))
   self.cache[key]=params
  result=b.copy().reshape(-1,2);y=q[['u_surface_m_s','v_surface_m_s']].to_numpy()
  for c,(K,nom,bias) in enumerate(self.cache[key]):result[:,c]+=K@(y[:,c]-nom-bias)
  return result.reshape(b.shape)

def pools(case,z,dom,attempts=False):
 """Stored effective pools; attempted slots reconstructed by the frozen acquisition rule."""
 h,k=case['history'],case['kind'];dev=pd.read_parquet(V21/'experiments/attribution/development_residuals.parquet');dev=dev[dev.tier=='O5'];out={}
 for st in ['fixed','moving']:
  if not attempts:
   if h.startswith('H'):
    v=load(V22/f'experiments/value/{h}_{k}_dx3_{st}_r24_effective_empirical.npz');q=pd.DataFrame(dict(node_id=v['obs_nodes'],t_start_s=v['obs_start'],t_end_s=v['obs_end'],clip_id=v['obs_clip'],correlation=v['obs_correlation'],u_surface_m_s=v['obs_y'][:,0],v_surface_m_s=v['obs_y'][:,1]));q['accepted']=True
   else:
    v=load(FINAL/f'experiments/independent/{h}_{k}_{st}_empirical.npz');q=pd.DataFrame(dict(node_id=v['obs_nodes'],t_start_s=v['obs_start'],t_end_s=v['obs_end'],u_surface_m_s=v['obs_y'][:,0],v_surface_m_s=v['obs_y'][:,1]));
    # Final J arrays omitted quality/clip identifiers; recover by matching frozen source acquisition supports.
    raw=raw_pool(z,dom,st,dev,2304);keys=['node_id','t_start_s','t_end_s'];q=q.merge(raw[keys+['clip_id','correlation','accepted']],on=keys,how='left',validate='one_to_one');assert q.clip_id.notna().all()
  else:q=raw_pool(z,dom,st,dev,2304 if h.startswith('J') else 2203)
  q['strategy']=st;q['pool_index']=np.arange(len(q));out[st]=q
 return out

def raw_pool(z,dom,strategy,dev,seed):
 rng=np.random.default_rng(seed);records=[];xy=z['xy'];ts=z['times'];b=z['background'];wet=z['weights']>0;times_obs=np.arange(8.,169.,24)
 for k,t in enumerate(times_obs):
  anchor=np.array([30.,30.]) if strategy=='fixed' else np.array([15+45*k/max(1,len(times_obs)-1),30.]);dist=np.linalg.norm(xy-anchor,axis=1);anchor=xy[np.argmin(dist)];pool=np.argsort(dist)[:min(40,len(xy))];clip=dev[dev.clip_id==rng.choice(dev.clip_id.unique())];offset=int(rng.integers(max(1,len(clip)-len(pool)*6)))
  for sub in range(6):
   tt=t+.3*sub;j=np.searchsorted(ts,tt)
   for i,node in enumerate(pool):
    dd=clip.iloc[(offset+sub*len(pool)+i)%len(clip)];good=dom.covers(LineString([anchor,xy[node]])) and wet[j,node] and dd.correlation>=.6;records.append(dict(node_id=node,t_start_s=tt,t_end_s=tt+.25,clip_id=f'{strategy}_{k}',correlation=dd.correlation,accepted=bool(good),err_u=dd.u_surface_m_s-dd.reference_u,err_v=dd.v_surface_m_s-dd.reference_v))
 q=pd.DataFrame(records);truth=integrated_sample(z['reference'],ts,q.t_start_s.to_numpy(),q.t_end_s.to_numpy(),q.node_id.to_numpy(int));q[['u_surface_m_s','v_surface_m_s']]=truth+q[['err_u','err_v']].to_numpy();return q

def store_result(group,case,z,q,p,meta):
 token=hashlib.sha256(json.dumps(dict(case=case['id'],**meta),sort_keys=True,default=str).encode()).hexdigest()[:20];pred=OUT/f'experiments/predictions/{group}_{token}.npz';inp=OUT/f'experiments/inputs/{group}_{token}.parquet';np.savez_compressed(pred,prediction=p.astype('f4'));q.to_parquet(inp,index=False);ids=q.node_id.to_numpy(int);unseen=np.ones(len(z['xy']),bool)
 if len(ids) and np.any(ids<0):cov={k:np.nan for k in coverage(q.iloc[:0],z)};um={'gain':np.nan}
 else:
  unseen[np.unique(ids)]=False;w=z['weights']*unseen[None];um=metric(p,z['reference'],z['background'],w);cov=coverage(q,z)
 evaluation='steady B source visual-reference holdout, logical0..1 support is not seconds' if str(meta.get('reference_class','')).startswith('B') else 'offline C numerical reference; all exposed; reference-independent support selection'
 return dict(configuration_id=token,**case,**meta,**metric(p,z['reference'],z['background'],z['weights']),**cov,valid_observations=len(q),unobserved_node_gain=um['gain'],prediction_file=str(pred.relative_to(OUT)),input_file=str(inp.relative_to(OUT)),context_file=f'experiments/contexts/{case["id"]}.npz',evaluation=evaluation)

def allocation():
 init();rows=[]
 for case in cases():
  z,dom=context(case);up=Updater(z,dom);ep=pools(case,z,dom);ap=pools(case,z,dom,True)
  for budget in [30,60,120]:
   if case['history'].startswith('J') and budget>60:continue
   if min(len(x) for x in ep.values())<budget:continue
   for resource,pool in [('effective',ep),('attempts',ap)]:
    for fraction in [0,.25,.5,.75,1]:
     nm=round(fraction*budget);nf=budget-nm;q=pd.concat([take(pool['fixed'],nf),take(pool['moving'],nm)],ignore_index=True);q=q[q.accepted].copy();up.cache.clear()
     for quality in ['ideal','empirical']:
      qq=q.copy()
      if quality=='ideal':qq[['u_surface_m_s','v_surface_m_s']]=integrated_sample(z['reference'],z['times'],qq.t_start_s.to_numpy(),qq.t_end_s.to_numpy(),qq.node_id.to_numpy(int))
      for method in ['V1','V2']:
       p=up.run(qq,method);meta=dict(total_budget=budget,mobile_fraction=fraction,fixed_budget=nf,mobile_budget=nm,resource=resource,quality=quality,method=method,attempted_observations=budget if resource=='attempts' else np.nan,attempted_proxy='equal vector slots' if resource=='attempts' else 'conditioned on retained vectors; acquisition attempts not priced',working_error_model='frozen H04 model for both qualities; not oracle covariance',shared_error_condition='source clip groups preserved');rows.append(store_result('allocation',case,z,qq,p,meta))
  table('mixed_sensing_all_results',rows);print('ALLOCATION',case['id'],len(rows),flush=True)

def quality_quantity():
 init();rows=[];anchors=[];real=[]
 from ceus_v2.src.fusion import observation_operator,map_geometry
 from ceus_v21.src.attribution import solve_detailed
 frozen=json.loads((ROOT/'ceus_v2/configs/frozen_fusion_model.json').read_text(encoding='utf8'))
 tiers=['O0','O1','O2','O3','O5','X_idealmotion_estpose','X_idealmotion_bg','X_truepose_bg']
 for h in ['CEUS_H06','CEUS_H07']:
  z0=load(V21/f'experiments/attribution/{h}_target.npz');z=dict(reference=z0['reference'],background=z0['background'],weights=z0['weight']*z0['wet'],xy=z0['xy'],times=z0['times']);np.savez_compressed(OUT/f'experiments/contexts/{h}_image.npz',**z);sources={t:pd.read_parquet(V21/f'experiments/attribution/{h}_{t}_common_frozen_v20_input.parquet') for t in tiers};common=set.intersection(*[set(q.query_id) for q in sources.values()]);ids=np.array(sorted(common));order=nested_order(len(ids));geometry=map_geometry()
  for N in [15,30,60,120]:
   if N>len(ids):continue
   selected=ids[order[:N]]
   for tier in tiers:
    q=sources[tier].set_index('query_id').loc[selected].reset_index();H,q=observation_operator(q,z['xy'],z['times'],geometry);bg=np.concatenate([np.ones((*z['background'].shape[:2],2)),z['background']],axis=-1);p,diag=solve_detailed(H,q,bg,z['xy'],z['times'],frozen);meta=dict(N_requested=N,quality=tier,method='frozen_sparse_source_updater',same_source_common_query_ids=True,quality_scope='O5 actual image chain; O1 oracle pose/surface; X ideal displacement and interactions; not monotone engineering achievement');row=store_result('quality',dict(history=h,kind='image',id=h+'_image'),z,q.assign(node_id=-1),p,meta);row['valid_observations']=len(q);row['node_ever_observed_fraction']=np.nan;row['unobserved_node_gain']=np.nan;rows.append(row)
  print('IMAGE_QUALITY_QUANTITY',h,len(rows),flush=True)
 table('quality_quantity_response',rows)
 for case in cases():
  if case['history'] not in ['H08','H09','J01','J02'] or case['kind'] not in ['amplitude','roughness']:continue
  z,dom=context(case);up=Updater(z,dom);pool=pools(case,z,dom);base=take(pool['moving'],30);extra=take(pool['fixed'],8);rng=np.random.default_rng(23053);model=up.model;beta=np.sqrt(model['shared']);truth=integrated_sample(z['reference'],z['times'],base.t_start_s.to_numpy(),base.t_end_s.to_numpy(),base.node_id.to_numpy(int));base[['u_surface_m_s','v_surface_m_s']]=truth+beta+rng.normal(0,.01,truth.shape);base=base.assign(noise_id=['mobile_'+str(i) for i in range(len(base))],noise_sd=.01,shared_group='COMMON_CAMERA',bias_correction=0.)
  ordinary=extra.copy();truthx=integrated_sample(z['reference'],z['times'],extra.t_start_s.to_numpy(),extra.t_end_s.to_numpy(),extra.node_id.to_numpy(int));noise=rng.normal(0,1,truthx.shape);ordinary[['u_surface_m_s','v_surface_m_s']]=truthx+beta+.01*noise;ordinary=ordinary.assign(noise_id=['extra_'+str(i) for i in range(8)],noise_sd=.01,shared_group='COMMON_CAMERA',bias_correction=0.)
  choices=[('mobile_only',base,np.nan),('same_source_exact_repeat',pd.concat([base,base.iloc[:8]],ignore_index=True),np.nan),('ordinary_fixed_shared',pd.concat([base,ordinary],ignore_index=True),.01)]
  for sd in [.001,.01,.05]:
   independent=ordinary.copy();independent[['u_surface_m_s','v_surface_m_s']]=truthx+sd*noise;independent['noise_sd']=sd;independent['shared_group']='INDEPENDENT';choices.append(('independent_velocity_anchor',pd.concat([base,independent],ignore_index=True),sd))
  for condition,q,sd in choices:
   for method in ['V1','V2']:
    p=up.run(q,method,known_noise=True);meta=dict(condition=condition,anchor_sd=sd,method=method,mobile_N=30,extra_N=len(q)-30,working_error_model='same frozen state covariance; declared controlled per-source R, no new value predictor',evidence='numerical independent-anchor capacity; not a real instrument',same_source_duplicates='exact same noise_id -> full repeated-error covariance',quality='controlled_shared');anchors.append(store_result('anchor',case,z,q,p,meta))
  print('FIELD_ANCHOR',case['id'],flush=True)
 table('independent_anchor_reconstruction',anchors);real_sensitivity(real)

def real_sensitivity(rows):
 from ceus_v22.src.lab_value import geometry_cache,predict
 models=json.loads((ROOT/'ceus_v2/configs/liege_model_inputs.json').read_text(encoding='utf8'))['models']
 for name in ['BD','BU','Ref']:
  z=load(V22/f'experiments/value/lab_{name}_unit_uniform.npz');g=next(x for x in models if x['layout']==name);dom=Polygon(g['boundary'],g['holes']);ctx=dict(background=z['background'],reference=z['reference'],weights=z['weights'],xy=z['xy'],times=z['logical_support'],ensemble=z['ensemble']);np.savez_compressed(OUT/f'experiments/contexts/LIEGE_{name}.npz',**ctx);m=json.loads((V22/'configs/frozen_value_model.json').read_text(encoding='utf8'));m['spatial_length_m']=.2;m['time_length_s']=1e12;up=Updater(ctx,dom,m);pool=pd.DataFrame(dict(node_id=z['obs_nodes'],t_start_s=z['obs_start'],t_end_s=z['obs_end'],clip_id=z['obs_clip'],correlation=z['obs_correlation'],u_surface_m_s=z['obs_y'][:,0],v_surface_m_s=z['obs_y'][:,1]));up.cache.clear()
  for n in [15,30,60]:
   q=take(pool,n)
   for method in ['V1','V2']:
    p=up.run(q,method,source_visual=True);row=store_result('real',dict(history=name,kind='steady',id='LIEGE_'+name),ctx,q,p,dict(facility='LIEGE',N_requested=n,method=method,reference_class='B steady visual mean',sampling='nested common source observation pool; fixed spatial test mask'));rows.append(row)
 from ceus_v21.src import bfh as re
 cfg=json.loads((V21/'configs/bfh_frozen_fusion.json').read_text(encoding='utf8'))
 for phi in [0,50,100]:
  z=load(V22/f'experiments/real/bfh_Phi{phi}_zero_unit_anchor0_CAUSAL.npz');t=z['time'];loc=z['location'];ref=z['reference'];bg=z['background'];edges=np.arange(np.floor(t.min()/40)*40,np.ceil(t.max()/40)*40+40,40)
  for revisit in [4,10,20]:
   pred=bg.copy();observed=set();input_masks=[];target_masks=[]
   for lo,hi in zip(edges[:-1],edges[1:]):
    test=(t>=lo)&(t<hi);eligible=~((t+2>=lo)&(t-2<hi));ids=np.sort(np.r_[*[np.flatnonzero(eligible&(loc==j))[::max(1,round(revisit/2))] for j in [0,1]]]);p,_=re.prediction('topology_fusion',t,loc,ref,bg,ids,cfg['temporal_length_s'],cfg['working_R_ratio'],'CAUSAL');pred[test]=p[test]
    used=ids[t[ids]+2<=t[test].max()] if test.any() else np.array([],int);observed.update(used.tolist());im=np.zeros(len(t),bool);im[used]=True;input_masks.append(im);target_masks.append(test)
   key=f'BFH_{phi}_r{revisit}';file=OUT/f'experiments/predictions/{key}.npz';np.savez_compressed(file,prediction=pred,reference=ref,background=bg,time=t,location=loc,block_input_mask=input_masks,block_target_mask=target_masks,block_edges=edges,available_time=t+2);err=np.mean(abs(pred-ref));be=np.mean(abs(bg-ref));rows.append(dict(facility='BFHGO3',history=f'Phi{phi}',kind='unsteady',method='frozen_topology_CAUSAL',revisit_s=revisit,valid_observations=len(observed),observation_count_definition='unique source rows actually available to at least one held-out target block',EPE=err,background_EPE=be,gain=1-err/be,prediction_file=str(file.relative_to(OUT)),reference_class='B overlapping source2s PIV; target thinning2s',sampling='40s blocked targets with2s support guard; t+2 causal availability; tail zero conditional'))
 table('real_experiment_resource_sensitivity',rows)
