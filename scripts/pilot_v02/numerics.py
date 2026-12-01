import numpy as np
from scipy.spatial import cKDTree
from scipy.interpolate import RBFInterpolator

def metrics(pred,ref,valid=None,roi=None):
 p=np.asarray(pred);r=np.asarray(ref);finite=np.isfinite(p).all(-1)&np.isfinite(r).all(-1)
 roi=np.ones(p.shape[:-1],bool) if roi is None else np.broadcast_to(roi,p.shape[:-1])
 reference=np.isfinite(r).all(-1)&roi
 m=finite&roi if valid is None else finite&np.asarray(valid)&roi
 if not m.any():return dict(n=0,epe=None,component_mae=[None,None],component_rmse=[None,None],roi_coverage=0.,reference_coverage=float(reference.sum()/max(roi.sum(),1)),common_coverage=0.)
 e=p[m]-r[m];speed=np.linalg.norm(r[m],axis=-1);sp=np.linalg.norm(p[m],axis=-1);magnitude=sp-speed
 relative=speed>1e-8;direction_valid=relative&(sp>1e-8)
 direction=np.degrees(np.arccos(np.clip(np.sum(p[m][direction_valid]*r[m][direction_valid],axis=-1)/(sp[direction_valid]*speed[direction_valid]),-1,1)))
 return dict(n=int(m.sum()),epe=float(np.linalg.norm(e,axis=-1).mean()),component_mae=np.mean(np.abs(e),axis=0).tolist(),component_rmse=np.sqrt(np.mean(e**2,axis=0)).tolist(),component_bias=e.mean(0).tolist(),magnitude_bias=float(magnitude.mean()),median_rme_percent=float(np.median(magnitude[relative]/speed[relative]*100)) if relative.any() else None,relative_error_count=int(relative.sum()),direction_error_deg=float(direction.mean()) if len(direction) else None,direction_error_count=int(direction_valid.sum()),max_error=float(np.linalg.norm(e,axis=-1).max()),roi_coverage=float(m.sum()/max(roi.sum(),1)),reference_coverage=float(reference.sum()/max(roi.sum(),1)),common_coverage=float(m.sum()/max(reference.sum(),1)))

def aggregate(starts,ends,values,window_starts,length,threshold=.8):
 result=[];coverage=[];count=[];support=[];last=float(np.max(ends));window_ends=np.minimum(window_starts+length,last)
 for start,end in zip(window_starts,window_ends):
  w=np.maximum(0,np.minimum(ends,end)-np.maximum(starts,start));w=w.reshape((-1,)+(1,)*(values.ndim-1));finite=np.isfinite(values);s=np.sum(w*finite,axis=0);cov=s/(end-start)
  n=np.sum((w>0)&finite,axis=0);numerator=np.sum(w*np.where(finite,values,0),axis=0)
  mean=np.divide(numerator,s,out=np.full_like(numerator,np.nan),where=s>0);mean[cov<threshold]=np.nan
  result.append(mean);coverage.append(cov);count.append(n);support.append(s)
 return dict(velocity=np.stack(result),support_fraction=np.stack(coverage),valid_duration_s=np.stack(support),valid_count=np.stack(count),t_start=np.asarray(window_starts),t_end=window_ends)

def interpolate(xy,values,observed,targets,method='idw',neighbors=24):
 good=np.asarray(observed)&np.isfinite(values).all(-1);source=xy[good];v=values[good]
 if len(source)==0:return np.full((len(targets),2),np.nan),'unpredictable_no_observations'
 if method=='none':return np.full((len(targets),2),np.nan),'none'
 actual=method
 if method=='rbf':
  if len(source)<=source.shape[1] or np.linalg.matrix_rank(source-source.mean(0))<source.shape[1]:actual='idw_fallback_rank_deficient'
  else:
   try:
    # Translation/scaling avoids false rank caused by large world-coordinate offsets.
    center=source.mean(0);span=np.ptp(source,axis=0);span=np.where(span>1e-8,span,1.);s=(source-center)/span;t=(targets-center)/span
    if np.linalg.matrix_rank(s,tol=1e-8)<source.shape[1]:actual='idw_fallback_rank_deficient'
    else:
     output=RBFInterpolator(s,v,neighbors=min(neighbors,len(source)),smoothing=1e-7)(t)
     if np.isfinite(output).all() and np.max(np.abs(output))<=100*max(1e-8,float(np.max(np.abs(v)))):return output,'rbf'
     actual='idw_fallback_unstable_rbf'
   except (np.linalg.LinAlgError,ValueError):actual='idw_fallback_numerical'
 if method=='nearest':return v[cKDTree(source).query(targets,k=1)[1]],'nearest'
 d,i=cKDTree(source).query(targets,k=min(neighbors,len(source)))
 if d.ndim==1:return v[i],actual
 weights=1/np.maximum(d,1e-10)**2
 return (weights[...,None]*v[i]).sum(1)/weights.sum(1)[:,None],actual
