"""Standalone numerical verification using actual prediction/reference arrays.
Does not import production modules, trust PASS labels, or certify physical truth.
"""
from pathlib import Path
import uuid,os,time
import numpy as np,pandas as pd,json,sys
from scipy.stats import spearmanr

def run(root):
 root=Path(root);rows=[];recomputed=[];cache={}
 def check(name,ok,detail=''):rows.append(dict(check=name,passed=bool(ok),detail=str(detail)))
 def close(name,a,b):check(name,np.isclose(a,b,rtol=3e-6,atol=1e-10),f'{a};{b}')
 def load(rel):
  rel=str(rel).replace('\\','/')
  if rel not in cache:
   with np.load(root/rel) as f:cache[rel]={k:f[k] for k in f.files}
  return cache[rel]
 def loss(p,r,w):
  e=np.linalg.norm(p-r,axis=-1);ok=(w>0)&np.isfinite(e);return np.average(e[ok],weights=w[ok]),np.average(e[ok]**2,weights=w[ok])/2
 for name in ['predictive_observation_value.csv','lab_predictive_observation_value.csv','final_independent_validation.csv','grid_value_metrics.csv','observation_age_response.csv']:
  d=pd.read_csv(root/'tables'/name);d=d[d.status=='EVALUATED'] if 'status' in d else d
  for r in d.itertuples():
   z=load(r.array_file);e,m=loss(z[r.method],z['reference'],z['weights']);be,bm=loss(z['background'],z['reference'],z['weights']);close('actual prediction EPE',e,r.EPE);close('actual realized MSE value',bm-m,r.realized_value_m2_s2);close('actual EPE gain',1-e/be,r.gain);recomputed.append(dict(source=name,history=r.history,method=r.method,array_file=r.array_file,EPE=e,realized_value_m2_s2=bm-m))
   if 'predicted_values' in z:close('recorded pre-reference value',z['predicted_values'][['V0','V1','V2'].index(r.method)],r.predicted_value_m2_s2)
   if name=='observation_age_response.csv':check('age-only observations causal',np.max(z['obs_end'])<=r.target_time_s+1e-12)
  if name in ['predictive_observation_value.csv','final_independent_validation.csv']:
   eff=d[d.budget=='effective'];g=eff.groupby(['history','kind','dx','revisit_s','quality','method']).n_observations.nunique();check('matched retained vector counts',bool((g<=1).all()))
   attempt=d[d.budget=='attempts'];check('matched attempted vector counts',bool((attempt.attempts==120).all()))
  cache.clear()
 # The full experimental source time chain is checked from included scalar arrays.
 d=pd.read_csv(root/'tables/bfh_full_support.csv')
 for r in d.itertuples():
  z=load(r.array_file);loc=z['location']==r.location;t=z['time'];ref=z['reference'];peak=t[np.flatnonzero(loc)[np.argmax(ref[loc])]];mask=loc&(np.ones(len(t),bool) if r.stage=='full' else t<peak-10 if r.stage=='rising' else abs(t-peak)<=10 if r.stage=='peak' else t>peak+10);e=abs(z[r.method][mask]-ref[mask]).mean();close('full BFH support EPE',e,r.EPE);check('source count retained',mask.sum()==r.n_targets)
 cache.clear()
 hq=pd.read_csv(root/'tables/full_BFH_hQ_background_validation.csv');raw_cache={}
 for r in hq.itertuples():
  if r.phi not in raw_cache:raw_cache[r.phi]=pd.read_csv(root/f'references/bfh/Phi{r.phi}_Inflow_Outflow_and_Stage_Hydrographs_HLSS.tab',sep=';',skiprows=2,header=None).apply(pd.to_numeric,errors='coerce')
  raw=raw_cache[r.phi];z=load(f'experiments/real/bfh_models/Phi{r.phi}_{r.tail}.npz');t=raw[0].to_numpy();peak=float(raw.loc[raw[1].idxmax(),0])
  if r.quantity.startswith('h_gauge'):j=int(r.quantity[7:]);ref=raw[j+6].to_numpy()/1000;pred=z['depth'][:,j]
  else:j=int(r.quantity[4:])-1;ref=raw[j+2].to_numpy()/1000;pred=z['Qout'][:,j]
  ok=np.isfinite(t)&np.isfinite(ref)&(t>=z['times'][0])&(t<=z['times'][-1]);ids=np.flatnonzero(ok)[::50];m=np.ones(len(ids),bool) if r.phase=='full' else t[ids]<peak-10 if r.phase=='rising' else abs(t[ids]-peak)<=10 if r.phase=='peak' else t[ids]>peak+10;ids=ids[m];err=np.interp(t[ids],z['times'],pred)-ref[ids];close('independent h/Q source RMSE',np.sqrt(np.mean(err**2)),r.RMSE)
 cache.clear()
 d=pd.read_csv(root/'tables/liege_full_support.csv')
 for r in d.itertuples():
  z=load(r.array_file);w=z['area']*z['test_mask'];e,_=loss(z[r.method],z['reference'],w);close('complete inherited Liège support EPE',e,r.EPE)
 cache.clear()
 d=pd.read_csv(root/'tables/shared_bias_identifiability.csv')
 for r in d.itertuples():
  z=load(r.array_file);check('design rank',np.linalg.matrix_rank(z['design'])==r.design_rank);close('actual signal estimate RMSE',np.sqrt(np.mean((z['estimated_state_increment']-z['reference_state_increment'])**2)),r.state_RMSE)
 # Common support across all frontends is an actual mask, not declared coverage.
 d=pd.read_csv(root/'tables/visual_frontend_comparison.csv')
 for r in d.itertuples():
  z=load(r.array_file);mask=z['common'];check('frontend common count',mask.sum()==r.common_n)
  if mask.any():close('frontend common EPE',np.linalg.norm(z[r.mode]-z['reference'],axis=-1)[mask].mean(),r.common_EPE)
 ext=load('experiments/vision/Bodart_frontends.npz');d=pd.read_csv(root/'tables/bodart_frontend_comparison.csv')
 for r in d.itertuples():
  target=ext['reference_'+r.reference_time_hypothesis];mask=np.isfinite(target).all(1)
  for method in ['NCC','Farneback','two_pass_PIV']:mask&=np.isfinite(ext[method]).all(1)
  check('external common count',mask.sum()==r.common_n)
  if mask.any():close('external actual common EPE',np.linalg.norm(ext[r.method]-target,axis=1)[mask].mean(),r.common_EPE)
 # Recompute ranks from array-derived values rather than accepting the summary.
 recal=pd.DataFrame(recomputed);summary=pd.read_csv(root/'tables/predictive_value_summary.csv')
 for filename,scope in [('predictive_observation_value.csv','exposed_city'),('final_independent_validation.csv','frozen_independent')]:
  original=pd.read_csv(root/'tables'/filename)
  for method,g in original[original.status=='EVALUATED'].groupby('method'):
   actual=recal[(recal.source==filename)&(recal.method==method)].realized_value_m2_s2.to_numpy();rank=spearmanr(g.predicted_value_m2_s2.to_numpy(),actual).statistic;expected=summary[(summary.scope==scope)&(summary.method==method)].rank_correlation.iloc[0];close('array-derived value ranking',rank,expected)
 out=root/'validation';out.mkdir(exist_ok=True);pd.DataFrame(rows).to_csv(out/'readback_checks.csv',index=False);recal.to_csv(out/'recomputed_primary_metrics.csv',index=False);report=dict(checks=len(rows),failed=sum(not r['passed'] for r in rows),primary_losses_recomputed=len(recomputed),scope='Stored predictions, realized losses, ranks, supports, source scalar sequences and frontend common masks; forecaster implementation covered by separate algebra/no-truth tests, not independently reimplemented here');(out/'numeric_readback.json').write_text(json.dumps(report,indent=2),encoding='utf8');(out/'readback_execution.json').write_text(json.dumps(dict(run_id=uuid.uuid4().hex,pid=os.getpid(),completed_unix_s=time.time(),root=str(root.resolve())),indent=2),encoding='utf8');print(json.dumps(report));return report

if __name__=='__main__':
 r=run(sys.argv[1] if len(sys.argv)>1 else Path(__file__).resolve().parents[1]);sys.exit(bool(r['failed']))
