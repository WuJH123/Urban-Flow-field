"""Truth-free low-rank/shrinkage expected-value calculation.

Only observable inputs enter predict(). No reference, injection labels or realized
errors are accepted. Calibration uses named H04 development residuals only.
"""
from .common import *
from scipy import linalg
from scipy.spatial import cKDTree
from scipy.spatial.distance import cdist
from scipy.sparse.csgraph import shortest_path
from ceus_v21.src.kernels import graph

def calibrate():
 d=pd.read_parquet(OLD/'experiments/attribution/development_residuals.parquet');d=d[d.tier=='O5'];e=d[['u_surface_m_s','v_surface_m_s']].to_numpy()-d[['reference_u','reference_v']].to_numpy();bias=np.median(e,axis=0);v=np.mean((e-bias)**2,axis=0);clip=d.assign(eu=e[:,0],ev=e[:,1]).groupby('clip_id')[['eu','ev']].mean().to_numpy();shared=np.var(clip,axis=0);bins=[]
 for lo,hi in [(0,.6),(.6,.8),(.8,1.01)]:
  mask=(d.correlation>=lo)&(d.correlation<hi);bins.append(dict(lo=lo,hi=hi,n=int(mask.sum()),variance=np.maximum(np.mean((e[mask]-bias)**2,axis=0),1e-6) if mask.any() else v))
 model=dict(bias=bias,variance=np.maximum(v,1e-6),shared=np.maximum(shared,1e-6),bias_uncertainty=np.sqrt(np.maximum(shared,1e-6)),bins=bins,training='H04 O5 only; historical pose/map assisted residuals, not calibrated field error',spatial_length_m=8.,time_length_s=10.,ensemble_shrinkage=.25,correlation_sensitivity=[-.5,0,.5],assumption='independent zero-mean prior nominal; unknown background/observation correlation sensitivity; no certified probability')
 dump(OUT/'configs/frozen_value_model.json',model);return clean(model)

def geometry_cache(xy,domain,length):
 A,L=graph(xy,domain);C=linalg.inv(np.eye(len(xy))+length**2*L.toarray());v=np.sqrt(np.diag(C));C=C/v[:,None]/v[None];D=shortest_path(A,directed=False);return dict(topology=C,euclidean=np.exp(-cdist(xy,xy)/length),geodesic=D,xy=xy)

def sample(field,times,obs_t,node_ids):
 # field: member,time,node,component or time,node,component
 f=np.asarray(field);single=f.ndim==3
 if single:f=f[None]
 right=np.clip(np.searchsorted(times,obs_t),1,len(times)-1);left=right-1;w=(obs_t-times[left])/(times[right]-times[left]);r=f[:,left,node_ids,:]*(1-w)[None,:,None]+f[:,right,node_ids,:]*w[None,:,None];return r[0] if single else r

def integrated_sample(field,times,starts,ends,node_ids):
 # Piecewise linear integration split at every model output, not midpoint-only.
 from ceus_v2.src.fusion import interval_weights
 f=np.asarray(field);single=f.ndim==3
 if single:f=f[None]
 result=[]
 for a,b,j in zip(starts,ends,node_ids):
  ids,w=interval_weights(times,float(a),float(b));result.append(np.einsum('mtd,t->md',f[:,ids,int(j),:],w))
 out=np.stack(result,axis=1);return out[0] if single else out

def predict(background,ensemble,xy,times,observations,weights,geometry,model,method='V2',reference_kind='image'):
 q=observations;nodes=q.node_id.to_numpy(int);starts=q.t_start_s.to_numpy();ends=q.t_end_s.to_numpy();ot=(starts+ends)/2;n=len(q);nt,nx,_=background.shape;idx=np.tile(np.arange(nx),nt);tt=np.repeat(times,nx);w=np.asarray(weights).reshape(-1);w=w/w.sum();pred=background.copy().reshape(-1,2);nom=integrated_sample(background,times,starts,ends,nodes) if method=='V2' else sample(background,times,ot,nodes);oe=integrated_sample(ensemble,times,starts,ends,nodes) if method=='V2' else sample(ensemble,times,ot,nodes)
 kernel=geometry['topology' if method=='V2' else 'euclidean'];temporal=np.exp(-abs(tt[:,None]-ot[None])/model['time_length_s']);Ks=kernel[idx[:,None],nodes[None]]*temporal;Kss=kernel[nodes[:,None],nodes[None]]*np.exp(-abs(ot[:,None]-ot[None])/model['time_length_s']);groups=q.clip_id.to_numpy();same=groups[:,None]==groups[None];results=[];pred_values=[];pred_intervals=[];updates=[]
 for c in [0,1]:
  dev=ensemble[:,:,:,c].reshape(len(ensemble),-1);anom=dev-dev.mean(0);obs=oe[:,:,c];oa=obs-obs.mean(0);den=max(len(ensemble)-1,1);shrink=model['ensemble_shrinkage'];variance=max(float(np.mean(anom**2)),1e-6);Bto=(1-shrink)*anom.T@oa/den+shrink*variance*Ks;Bss=(1-shrink)*oa.T@oa/den+shrink*variance*Kss;prior=(1-shrink)*np.sum(anom**2,axis=0)/den+shrink*variance
  if reference_kind=='source_visual':
   rv=np.full(n,.000256);sv=.0000256;bias=0.;uncert=.005
  else:
   rv=np.full(n,model['variance'][c]);
   if method=='V2':
    for bn in model['bins']:rv[(q.correlation>=bn['lo'])&(q.correlation<bn['hi'])]=bn['variance'][c]
   sv=model['shared'][c] if method=='V2' else 0.;bias=model['bias'][c] if method=='V2' else 0.;uncert=model['bias_uncertainty'][c] if method=='V2' else 0.
  R=np.diag(rv)+sv*same;M=Bss+R+np.eye(n)*1e-8;K=linalg.solve(M,Bto.T,assume_a='pos',check_finite=False).T;innovation=q[['u_surface_m_s','v_surface_m_s']].to_numpy()[:,c]-nom[:,c]-bias;pred[:,c]+=K@innovation
  if method=='V0':value=float(np.mean(prior)*np.mean(np.max(Ks,axis=1)))
  elif method=='V1':value=float(np.sum(w[:,None]*K*Bto))
  else:
   values=[];a=float(np.sum(w[:,None]*K*Bto));r=float(np.sum(w[:,None]*K*K*rv[None]));shared_square=0.
   for group in np.unique(groups):shared_square+=float(np.sum(w*np.sum(K[:,groups==group],axis=1)**2))
   r+=sv*shared_square;b=a-r-1e-8*float(np.sum(w[:,None]*K*K));u=uncert**2*shared_square
   for rho in model['correlation_sensitivity']:
    # Exact trace identity from K(Bss+R+jitter I)=Bto. Avoid forming K M K^T.
    values.append(float(2*(1-rho)*a-(1-rho)**2*b-r-u))
   value=min(values);pred_intervals.extend(values)
  pred_values.append(value);updates.append(np.sqrt(np.sum(w*(K@innovation)**2)));results.append(float(w@prior))
 score=float(np.mean(pred_values));summary=dict(predicted_value_m2_s2=score,predicted_lower_m2_s2=float(min(pred_intervals)) if pred_intervals else score,predicted_upper_m2_s2=float(max(pred_intervals)) if pred_intervals else score,predicted_prior_risk_m2_s2=np.mean(results),decision='USE' if score>0 else 'BACKGROUND',update_RMS=np.mean(updates),model_probability_calibrated=False)
 return pred.reshape(background.shape),summary
