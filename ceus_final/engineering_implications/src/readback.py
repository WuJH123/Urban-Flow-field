"""Independent numerical audit. No production updater/metric imports."""
from pathlib import Path
import numpy as np,pandas as pd,json,sys,hashlib,uuid,time

def run(root):
 root=Path(root).resolve();checks=[];metrics=[];cache={}
 def load(path):
  path=str(path).replace('\\','/')
  if path not in cache:
   with np.load(root/path,allow_pickle=False) as f:cache[path]={k:f[k] for k in f.files}
  return cache[path]
 def check(name,ok,detail=''):checks.append(dict(check=name,passed=bool(ok),detail=str(detail)))
 def close(name,a,b,atol=5e-9):check(name,np.isclose(a,b,rtol=5e-6,atol=atol,equal_nan=True),f'{a};{b};numerical_atol={atol}')
 def err(pred,ref,bg,w):
  e=np.linalg.norm(pred.astype(float)-ref.astype(float),axis=-1);b=np.linalg.norm(bg.astype(float)-ref.astype(float),axis=-1);ok=(w>0)&np.isfinite(e)&np.isfinite(b)
  if not ok.any():return np.nan,np.nan,np.nan
  ep=np.average(e[ok],weights=w[ok]);bp=np.average(b[ok],weights=w[ok]);return ep,bp,1-ep/bp if bp>0 else np.nan
 for name in ['mixed_sensing_all_results','quality_quantity_response','independent_anchor_reconstruction','real_experiment_resource_sensitivity']:
  d=pd.read_csv(root/'tables'/f'{name}.csv')
  for r in d.to_dict('records'):
   p=load(r['prediction_file']);pred=p['prediction']
   if r.get('facility')=='BFHGO3':
    ep=np.mean(abs(pred-p['reference']));be=np.mean(abs(p['background']-p['reference']));gain=1-ep/be
    for im,tm in zip(p['block_input_mask'],p['block_target_mask']):
     check('BFH held-out source support separated',not np.any(im&tm));check('BFH no exclusively-future supplied inputs',not im.any() or p['available_time'][im].max()<=p['time'][tm].max());lo=p['time'][tm].min() if tm.any() else -np.inf;hi=p['time'][tm].max() if tm.any() else np.inf;check('BFH2s overlap guard',not np.any(im&((p['time']+2>=lo)&(p['time']-2<=hi))))
   else:
    z=load(r['context_file']);ep,be,gain=err(pred,z['reference'],z['background'],z['weights']);q=pd.read_parquet(root/str(r['input_file']).replace('\\','/'));check('actual observation count',len(q)==r['valid_observations'])
    if r.get('facility')=='LIEGE':check('Liège source observations excluded from spatial targets',not np.any(z['weights'][:,q.node_id.to_numpy(int)]>0))
    if name=='mixed_sensing_all_results':
     check('effective budgets equal entered vectors',r['resource']!='effective' or len(q)==r['total_budget']);check('attempt budget retained or rejected',r['resource']!='attempts' or len(q)<=r['total_budget']);check('accepted observation mask true',q.accepted.all());check('physical intervals valid',((q.t_end_s>q.t_start_s)&(q.t_start_s>=z['times'][0])&(q.t_end_s<=z['times'][-1])).all());close('node coverage denominator',q.node_id.nunique()/len(z['xy']),r['node_ever_observed_fraction'])
   # Production records float64 metrics while compact predictions use float32.
   # Bound the gain round-off using stored-value ULP and the actual denominator.
   ulp=float(np.max(abs(np.spacing(pred)))) if pred.size else 0.;gain_atol=max(5e-9,2*np.sqrt(2)*ulp/max(be,1e-12));close('stored prediction EPE',ep,r['EPE']);close('reference support background EPE',be,r['background_EPE']);close('actual gain',gain,r['gain'],gain_atol);metrics.append(dict(source=name,configuration_id=r.get('configuration_id'),EPE=ep,background_EPE=be,gain=gain,gain_roundoff_bound=gain_atol));cache={k:v for k,v in cache.items() if 'contexts' in k}
 d=pd.read_csv(root/'tables/mixed_sensing_all_results.csv');check('all config IDs unique',d.configuration_id.is_unique);check('all prediction paths unique',d.prediction_file.is_unique)
 # Regret and process-weighted summaries are directly recomputed from individual designs.
 r=pd.read_csv(root/'tables/configuration_regret.csv');keys=['history','kind','total_budget','resource','quality','method'];expected=r.groupby(keys).gain.transform('max')-r.gain;check('all case regret definitions',np.allclose(expected,r.regret,atol=1e-12))
 a=pd.read_csv(root/'tables/mixed_sensing_budget_response.csv')
 for rr in a.to_dict('records'):
  q=r.copy()
  for k in ['total_budget','resource','quality','method','mobile_fraction']:q=q[q[k]==rr[k]]
  if rr['scope']=='common6_H_processes':q=q[q.history.str.startswith('H')]
  close('equal-process mean gain',q.groupby('history').gain.mean().mean(),rr['mean_gain']);close('worst declared scenario',q.gain.min(),rr['worst_case_gain']);close('equal-process mean regret',q.groupby('history').regret.mean().mean(),rr['mean_regret'])
 held=pd.read_csv(root/'tables/grouped_configuration_evaluation.csv')
 for rr in held.to_dict('records'):
  check('held-out whole process excluded',rr['held_out_history'] not in rr['training_histories'].split(';'));g=r.copy()
  for k in ['total_budget','resource','quality','method']:g=g[g[k]==rr[k]]
  train=g[g.history.isin(rr['training_histories'].split(';'))];pp=train.groupby(['mobile_fraction','history']).agg(gain=('gain','mean'),regret=('regret','mean')).reset_index();scores=pp.groupby('mobile_fraction').agg(mean_gain=('gain','mean'),mean_regret=('regret','mean'));scores['worst_case']=train.groupby('mobile_fraction').gain.min();scores['max_regret']=train.groupby('mobile_fraction').regret.max();col=rr['criterion'];expected=scores.reset_index().sort_values([col,'mobile_fraction'],ascending=[col in ['mean_regret','max_regret'],True]).iloc[0].mobile_fraction;close('configuration chosen on training processes only',expected,rr['selected_mobile_fraction'])
 st=pd.read_csv(root/'tables/street_segment_reconstruction_metrics.csv',dtype={'graph_component_ids':'string'},low_memory=False)
 for cid,g in st.groupby('configuration_id'):
  rr=g.iloc[0];z=load(rr.context_file);p=load(rr.prediction_file)['prediction'];labels=load(rr.support_file)['street_index'];q=pd.read_parquet(root/str(rr.input_file).replace('\\','/'))
  point_error=np.linalg.norm(p.astype(float)-z['reference'].astype(float),axis=-1)
  for item in g.to_dict('records'):
   mask=labels==item['street_index'];w=z['weights']*mask[None];ok=(w>0)&np.isfinite(point_error);ep=np.average(point_error[ok],weights=w[ok]) if ok.any() else np.nan;close('actual street support EPE',ep,item['EPE']);close('street area-time support weight',w.sum(),item['support_weight_sum']);check('street direct observation incidence',bool(np.isin(q.node_id.to_numpy(),np.flatnonzero(mask)).any())==item['observed_street'])
  cache={k:v for k,v in cache.items() if 'contexts' in k}
 matched=pd.read_csv(root/'tables/common_unobserved_street_benefits.csv')
 for rr in matched.to_dict('records'):
  z=load(rr['context_file']);p=load(rr['prediction_file'])['prediction'];labels=load(rr['support_file'])['street_index'];ids=[int(s[1:]) for s in str(rr['street_ids']).split(';') if s.startswith('S')];mask=np.isin(labels,ids)&(labels>=0);ep,bp,gg=err(p,z['reference'],z['background'],z['weights']*mask[None]);close('same unobserved street target gain',gg,rr['gain']);cache={k:v for k,v in cache.items() if 'contexts' in k}
 # Equivalent quantities are discrete feasible counts, never extrapolated.
 eq=pd.read_csv(root/'tables/equivalent_observation_quantity.csv');quality=pd.read_csv(root/'tables/quality_quantity_response.csv')
 for rr in eq.to_dict('records'):
  q=quality[(quality.history==rr['history'])&(quality.quality=='O5')];ach=q[q.gain>=rr['target_gain']-1e-12];expect=ach.N_requested.min() if len(ach) else np.nan;close('equivalent minimum tested count',expect,rr['equivalent_minimum_tested_N'])
 # Real geographical products retain CRS and row-level metric provenance.
 import geopandas as gpd
 for name in ['observed_street_segments','background_velocity_error','fixed_sensing_gain','mobile_sensing_gain','hybrid_sensing_gain','remaining_information_gaps']:
  g=gpd.read_file(root/f'maps/{name}.gpkg');check('GIS CRS EPSG2154',g.crs.to_epsg()==2154);check('valid map geometries',g.geometry.is_valid.all());check('map named source street',g.road_name.notna().all())
 report=dict(checks=len(checks),failed=sum(not x['passed'] for x in checks),actual_config_losses=len(metrics),street_rows=len(st),matched_street_rows=len(matched),run_id=uuid.uuid4().hex,completed_unix_s=time.time(),scope='independent actual-array losses, street supports, counts, regrets, grouped exclusion, discrete equivalent quantities and GIS; not new physical truth or covariance calibration')
 (root/'validation').mkdir(exist_ok=True);pd.DataFrame(checks).to_csv(root/'validation/independent_checks.csv',index=False);pd.DataFrame(metrics).to_csv(root/'validation/recomputed_configuration_losses.csv',index=False);(root/'validation/independent_readback.json').write_text(json.dumps(report,indent=2),encoding='utf8');print(json.dumps(report));return report
if __name__=='__main__':sys.exit(bool(run(sys.argv[1])['failed']))
