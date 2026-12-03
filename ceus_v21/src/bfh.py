from .common import *
from scipy import linalg
def prepare():
 cfg=json.loads((OLD/'configs/bfh_model_inputs.json').read_text(encoding='utf8'));cases=[];registry=[]
 for phi in [0,50,75,90,100]:
  p=ROOT/f'local_validation_v1/sources/experiment/Phi{phi}_U_InflowHydrograph_HLSS.tab';d=pd.read_csv(p,sep=';',skiprows=2,header=None).apply(pd.to_numeric,errors='coerce')
  for j,loc in [(1,'PRS'),(2,'PLS')]:
   good=d[j].notna();registry.append(dict(case_id=f'Phi{phi}_HLSS',storage_configuration=phi,inflow_type='HLSS',velocity_location=loc,velocity_variable='scalar source surface speed',time_start_s=d.loc[good,0].min(),time_end_s=d.loc[good,0].max(),records=int(good.sum()),time_support='2s/50frames source PIV averaging; table step0.04s overlapping support',time_anchor='UNKNOWN; centered main, +/-1s sensitivity; conservative available=t+2s',velocity_reference_available=True,reference_class='B_VISUAL_PIV',sha256=sha(p)))
  if phi not in [0,50,100]:continue
  base=next(c for c in cfg['cases'] if c['phi']==phi);qpath=ROOT/f'local_validation_v1/sources/experiment/Phi{phi}_Inflow_Outflow_and_Stage_Hydrographs_HLSS.tab';q=pd.read_csv(qpath,sep=';',skiprows=2,header=None).apply(pd.to_numeric,errors='coerce');ok=q[0].notna()&q[1].notna();t=q.loc[ok,0].to_numpy();v=q.loc[ok,1].to_numpy()/1000;case=dict(base);case.update(case=f'BFH_Phi{phi}_HLSS',history='HLSS',source_file=str(qpath.relative_to(ROOT)),sha256=sha(qpath),inflow_times_s=t[::25],inflow_m3_s=v[::25],t_start_s=float(t[0]),t_end_s=float(t[-1]));cases.append(case)
 for phi,hist in [(50,'HSLS'),(100,'HLLL')]:registry.append(dict(case_id=f'Phi{phi}_{hist}',storage_configuration=phi,inflow_type=hist,velocity_reference_available=False,time_support='h/Q reference only; never invent speed'))
 table(OUT/'tables/bfh_velocity_reference_registry.csv',registry);cfg['cases']=cases;dump(OUT/'configs/bfh_velocity_model_inputs.json',cfg)
 worker=(OLD/'src/bfh_worker.py').read_text(encoding='utf8');worker=worker.replace('times=[];depth=[];flows=[];vol=[];flux=[];','times=[];depth=[];flows=[];vol=[];flux=[];velocity=[];')
 worker=worker.replace("times.append(t+start);h=", "hu=d.quantities['xmomentum'].centroid_values;hv=d.quantities['ymomentum'].centroid_values;hh=np.maximum(d.quantities['stage'].centroid_values-z,.0001);velocity.append(np.c_[hu[ids]/hh[ids],hv[ids]/hh[ids]]);times.append(t+start);h=")
 worker=worker.replace('times=ts,depth=depth,','times=ts,depth=depth,depth_average_velocity=velocity,')
 (OUT/'src/bfh_velocity_worker.py').write_text(worker,encoding='utf8',newline='\n');return cfg
def models():
 cfg=prepare();p=OUT/'experiments/bfh_fusion/models';p.mkdir(exist_ok=True)
 with (OUT/'logs/bfh_models.log').open('w',encoding='utf8') as f:r=subprocess.run([str(ROOT/'.venv-hydro-v1/Scripts/python.exe'),str(OUT/'src/bfh_velocity_worker.py'),str(OUT/'configs/bfh_velocity_model_inputs.json'),str(p)],stdout=f,stderr=subprocess.STDOUT)
 if r.returncode:raise RuntimeError('BFH velocity models failed')
def data(phi,alpha=1.,anchor=0.):
 p=ROOT/f'local_validation_v1/sources/experiment/Phi{phi}_U_InflowHydrograph_HLSS.tab';d=pd.read_csv(p,sep=';',skiprows=2,header=None).apply(pd.to_numeric,errors='coerce');z=load(OUT/f'experiments/bfh_fusion/models/BFH_Phi{phi}_HLSS.npz');times=[];locs=[];reference=[];background=[]
 for loc in [0,1]:
  good=d[0].notna()&d[loc+1].notna();g=d[good].iloc[::50];speed=np.linalg.norm(z['depth_average_velocity'][:,loc],axis=-1)
  for row in g.itertuples(index=False,name=None):
   t=float(row[0]);a=t-1+anchor;b=t+1+anchor
   if a<z['times'][0] or b>z['times'][-1]:continue
   knots=np.r_[a,z['times'][(z['times']>a)&(z['times']<b)],b];bg=float(np.trapezoid(np.interp(knots,z['times'],speed),knots)/2)*alpha;times.append(t);locs.append(loc);reference.append(row[loc+1]);background.append(bg)
 return np.array(times),np.array(locs),np.array(reference),np.array(background)
def prediction(method,t,loc,ref,bg,ids,lt,rv,mode):
 out=bg.copy();ages=np.full(len(t),np.nan);memo={}
 for i in range(len(t)):
  valid=ids[(t[ids]+2<=t[i])] if mode=='CAUSAL' else ids
  if not len(valid):continue
  ages[i]=t[i]-np.max(t[valid]) if mode=='CAUSAL' else np.min(abs(t[i]-t[valid]));same=valid[loc[valid]==loc[i]]
  if method=='background':continue
  if method=='time_linear':
   if len(same):out[i]=ref[same[np.argmax(t[same])]] if mode=='CAUSAL' else np.interp(t[i],t[same],ref[same])
   continue
  key=tuple(valid)
  if key not in memo:
   temporal=np.exp(-abs(t[valid,None]-t[valid][None])/lt);spatial=np.where(loc[valid,None]==loc[valid][None],1,.12 if method=='topology_fusion' else .4);K=temporal*spatial;mean=np.mean(ref[valid]);delta=ref[valid]-bg[valid] if method!='gp' else ref[valid]-mean;memo[key]=(linalg.solve(K+np.eye(len(valid))*rv,delta,assume_a='pos',check_finite=False),mean)
  coef,mean=memo[key];cross=np.exp(-abs(t[i]-t[valid])/lt)*np.where(loc[i]==loc[valid],1,.12 if method=='topology_fusion' else .4);out[i]=(bg[i] if method!='gp' else mean)+cross@coef
 return out,ages
def run():
 models();t,loc,r,b=data(0);dev=[]
 for lt in [5.,15.,30.]:
  test=(t>=90)&(t<=130);ids=np.flatnonzero(~test&(np.abs(t-110)>22))[::5]
  p,_=prediction('residual_update',t,loc,r,b,ids,lt,.1,'OFFLINE');dev.append(dict(length_s=lt,MAE=float(abs(p[test]-r[test]).mean())))
 lt=min(dev,key=lambda x:x['MAE'])['length_s'];dump(OUT/'configs/bfh_frozen_fusion.json',dict(development_case='Phi0_HLSS',temporal_length_s=lt,working_R_ratio=.1,causal_available_time='t+2s conservatively covers unknown source time anchor',cross_location_covariance='working hydraulic-corridor proxy .12; Euclidean baseline .4; not calibrated sensor covariance'));rows=[];phases=[]
 profile=pd.read_csv(OLD/'tables/fagour_profile_alpha.csv');a=float(profile[profile.section.isin(['S1','S2'])].alpha_constant.median())
 for phi in [0,50,100]:
  for alpha in [1.,a]:
   t,loc,ref,bg=data(phi,alpha);peak=t[np.argmax(ref)]
   for block in [(90,130),(150,190),(210,250)]:
    test=(t>=block[0])&(t<=block[1]);eligible=~((t+1>=block[0])&(t-1<=block[1]))
    if not test.any():continue
    for revisit in [2,10,30]:
     # Independent per-location thinning of actual source timestamps, no synthetic truth.
     ids=np.r_[*[np.flatnonzero(eligible&(loc==j))[::max(1,revisit//2)] for j in [0,1]]];ids=np.sort(ids);single=ids[loc[ids]==0]
     for observation_type,train in [('both_locations',ids),('PRS_only',single)]:
      for mode in ['CAUSAL','OFFLINE']:
       preds={}
       for method in ['background','time_linear','gp','residual_update','topology_fusion']:
        pred,age=prediction(method,t,loc,ref,bg,train,lt,.1,mode);preds[method]=pred;err=abs(pred-ref);base=abs(bg-ref);rows.append(dict(case=f'Phi{phi}_HLSS',alpha=alpha,block_start=block[0],block_end=block[1],revisit_s=revisit,observations=observation_type,mode=mode,method=method,n_input=len(train),n_test=int(test.sum()),EPE=err[test].mean(),RMSE=np.sqrt(np.mean((pred[test]-ref[test])**2)),background_EPE=base[test].mean(),gain=1-err[test].mean()/base[test].mean(),max_observation_age_s=np.nanmax(age[test]) if np.isfinite(age[test]).any() else None,peak_speed=pred[test].max(),reference_peak_speed=ref[test].max(),peak_time_s=t[np.flatnonzero(test)[np.argmax(pred[test])]],reference_peak_time_s=t[np.flatnonzero(test)[np.argmax(ref[test])]],reference_scope='two local scalar PIV speeds only, no dense instantaneous truth'))
        for phase,m in [('rising',t<peak-10),('peak',abs(t-peak)<=10),('recession',t>peak+10)]:
         mm=m&test
         if mm.any():phases.append(dict(**{k:rows[-1][k] for k in ['case','alpha','revisit_s','mode','method','observations','block_start']},phase=phase,n=int(mm.sum()),EPE=err[mm].mean(),background_EPE=base[mm].mean()))
       name=f'Phi{phi}_a{alpha:.3f}_{block[0]}_r{revisit}_{observation_type}_{mode}';np.savez_compressed(OUT/f'experiments/bfh_fusion/{name}.npz',time=t,location=loc,reference=ref,observation_ids=train,test_mask=test,available_time=t+2,**preds)
   print('BFH_FUSION',phi,alpha,flush=True)
 table(OUT/'tables/bfh_temporal_holdout_metrics.csv',rows);table(OUT/'tables/bfh_hydrograph_phase_metrics.csv',phases);table(OUT/'tables/bfh_causal_offline_comparison.csv',rows)
if __name__=='__main__':run()
