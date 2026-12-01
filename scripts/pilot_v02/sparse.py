"""Frozen missingness, explicit fallback and offline temporal interpolation."""
from .common import *
from .numerics import interpolate,metrics
import xarray as xr,warnings

def frozen_mask(xy,nt,rate,task,seed):
 rng=np.random.default_rng(seed);n=len(xy);mask=np.zeros((nt,n),bool)
 if task=='random_space':
  for t in range(nt):mask[t,rng.choice(n,max(1,round(n*rate)),replace=False)]=True
 elif task=='spatial_block':
  angle=rng.uniform(0,2*np.pi);projection=xy@np.array([np.cos(angle),np.sin(angle)]);order=np.argsort(projection);missing=n-max(1,round(n*rate));begin=int(rng.integers(0,n-missing+1));mask[:]=True;mask[:,order[begin:begin+missing]]=False
 elif task=='temporal_gap':
  keep=max(2,round(nt*rate));missing=nt-keep;begin=int(rng.integers(0,keep+1));mask[:]=True;mask[begin:begin+missing]=False
 elif task=='moving_fov':
  angle=rng.uniform(0,2*np.pi);axis=np.array([np.cos(angle),np.sin(angle)]);perp=np.array([-axis[1],axis[0]]);span=np.ptp(xy@axis);offset=rng.uniform(-.2,.2)*np.ptp(xy@perp);reverse=rng.integers(0,2)
  for t in range(nt):
   phase=t/max(nt-1,1);phase=1-phase if reverse else phase;center=xy.mean(0)+axis*(phase-.5)*span+perp*offset;mask[t,np.argsort(np.linalg.norm(xy-center,axis=1))[:max(1,round(n*rate))]]=True
 else:raise ValueError(task)
 return mask

def predict(xy,times,values,observed,method,history,neighbors=24):
 pred=np.full_like(values,np.nan);actual=[];obs=observed&np.isfinite(values).all(-1)
 if method=='historical_mean':return np.broadcast_to(history,values.shape).copy(),'historical_mean_development_only'
 if method=='spacetime_idw':
  coords=np.concatenate([np.tile(xy,(len(times),1)),np.repeat(times,len(xy))[:,None]],axis=1)
  a,tag=interpolate(coords,values.reshape(-1,2),obs.ravel(),coords,'idw',neighbors);return a.reshape(values.shape),'spacetime_'+tag
 if method=='temporal_linear':
  for j in range(len(xy)):
   ids=np.flatnonzero(obs[:,j])
   if len(ids)<2:continue
   for c in range(2):pred[:,j,c]=np.interp(times,times[ids],values[ids,j,c],left=np.nan,right=np.nan)
  return pred,'temporal_linear_bidirectional_offline_no_extrapolation'
 for t in range(len(times)):
  pred[t],tag=interpolate(xy,values[t],obs[t],xy,method,neighbors);actual.append(tag)
 return pred,'|'.join(sorted(set(actual)))

def run(cfg,resume=True):
 folder=OUT/'reconstruction';folder.mkdir(parents=True,exist_ok=True);rows=[];contexts=[]
 for case in ['01_particles_expanded','01_mesh_expanded']:
  p=OUT/'velocity_fields'/case/'openpiv/pairs.zarr'
  if not p.exists():continue
  ds=xr.open_zarr(p).load();contexts.extend([(case+'_A',ds,True),(case+'_B',ds,False)])
 for test in [1,4]:
  p=OUT/'velocity_fields'/f'washtreet_test{test}_regression'/'openpiv/pairs.zarr'
  if p.exists():contexts.append((f'washtreet_test{test}_visual_holdout',xr.open_zarr(p).load(),None))
 for name,ds,synthetic_A in contexts:
  velocity=ds.velocity.values.reshape(len(ds.time),-1,2);reference=ds.reference.values.reshape(velocity.shape) if 'reference' in ds else velocity.copy();xy=np.c_[ds.world_x.values.ravel(),ds.world_y.values.ravel()];t=ds.time.values;boundary=2 if name.startswith('01') else 10;testids=np.flatnonzero(ds.t_start.values>=boundary);dev=ds.t_end.values<=boundary
  ids=np.linspace(0,len(xy)-1,min(len(xy),cfg['sparse']['max_spatial_points'])).astype(int);testids=testids[np.linspace(0,len(testids)-1,min(len(testids),cfg['sparse']['max_time_steps'])).astype(int)]
  target=reference[testids][:,ids];inputs=target.copy() if synthetic_A is True else velocity[testids][:,ids];xy=xy[ids];times=t[testids]
  development_values=(reference if synthetic_A is True else velocity)[dev][:,ids]
  with warnings.catch_warnings():warnings.simplefilter('ignore');history=np.nanmean(development_values,axis=0)
  np.savez_compressed(folder/(name+'_context.npz'),xy=xy,times=times,reference=target,inputs=inputs,history=history,development_values=development_values,development_end_s=boundary,test_start=ds.t_start.values[testids],development_t_end=ds.t_end.values[dev],source_time_index=testids)
  reference_kind='C_simulation' if name.startswith('01') else 'D_visual_holdout_not_independent_physics'
  for seed in cfg['sparse']['seeds']:
   for rate in cfg['sparse']['retention']:
    for task in cfg['sparse']['tasks']:
     observed=frozen_mask(xy,len(times),rate,task,seed)&np.isfinite(inputs).all(-1);holdout=~observed&np.isfinite(target).all(-1)
     stem=f'{name}_{seed}_{rate:g}_{task}';np.savez_compressed(folder/(stem+'_mask.npz'),observed=observed,holdout=holdout,observed_values=np.where(observed[...,None],inputs,np.nan))
     for method in cfg['sparse']['methods']:
      path=folder/(stem+'_'+method+'.npz');clock=time.perf_counter()
      if resume and path.exists():
       cache=np.load(path);pred=cache['prediction'];actual=str(cache['actual_method']);elapsed=float(cache['elapsed_s'])
      else:
       pred,actual=predict(xy,times,inputs,observed,method,history,cfg['sparse']['neighbors']);elapsed=time.perf_counter()-clock;pred[observed]=inputs[observed];np.savez_compressed(path,prediction=pred,actual_method=actual,elapsed_s=elapsed)
      record=metrics(pred,target,holdout,holdout);record.update(context=name,reference_kind=reference_kind,seed=seed,target_retention=rate,actual_retention=float(observed.mean()),task=task,method=method,actual_method=actual,elapsed_s=elapsed,eligible_targets=int(holdout.sum()),prediction_file=path.relative_to(OUT).as_posix(),spatial_topology='single_rectangle_no_verified_obstacle_or_water_connectivity',missing_extent_m=float(np.ptp(xy[~observed.any(0),0])) if (~observed.any(0)).sum()>1 else 0);rows.append(record)
  print('SPARSE',name,len(rows),flush=True)
 mask_files=sorted(folder.glob('*_mask.npz'));unique=set();mask_counts=[]
 for f in mask_files:
  with np.load(f) as z:unique.add(hashlib.sha256(z['observed'].tobytes()+z['holdout'].tobytes()).hexdigest())
 for context,_,_ in contexts:
  for task in cfg['sparse']['tasks']:
   files=list(folder.glob(context+'_*_'+task+'_mask.npz'));hashes=[]
   for f in files:
    with np.load(f) as z:hashes.append(hashlib.sha256(z['observed'].tobytes()).hexdigest())
   mask_counts.append(dict(context=context,task=task,masks=len(files),distinct_masks=len(set(hashes))))
 table(folder/'mask_diversity.csv',mask_counts)
 table(folder/'sparse_metrics.csv',rows);dump(folder/'protocol.json',dict(trials=len(rows),mask_files=len(mask_files),distinct_mask_arrays=len(unique),seeds=cfg['sparse']['seeds'],retention=cfg['sparse']['retention'],contexts=[c[0] for c in contexts],physical_simulations=1,real_experiments=len([c for c in contexts if 'washtreet' in c[0]]),seed_variation='random nodes; random block orientation/position; random gap start; random FOV direction/offset',temporal_mode='offline_bidirectional',historical_mean='development_only_no_test_mean',rbf=dict(kernel='thin_plate_spline',smoothing=1e-7,neighbors=cfg['sparse']['neighbors'],coordinate_normalization='center and observed per-axis range',rank_tolerance=1e-8,finite_output_guard='max abs prediction <=100*max abs observed velocity; otherwise explicit IDW fallback',guard_uses_test_reference=False),topology_status='UNVERIFIED_obstacles_not_encoded_no_topology_claim',confidence_intervals='not_calibrated',cache_warning='resume only under unchanged context/config; CLI signatures enforce invalidation'))
