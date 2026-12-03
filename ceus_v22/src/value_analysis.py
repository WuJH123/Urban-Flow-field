from .common import *
from scipy.stats import spearmanr
def summarize(file,prefix='',exclude=()):
 d=pd.read_csv(file);d=d[(d.status=='EVALUATED')&~d.history.isin(exclude)].copy();d['actual_positive']=d.realized_value_m2_s2>0;d['accepted']=d.predicted_value_m2_s2>0;rows=[];regret=[];cal=[]
 for method,g in d.groupby('method'):
  x=g.predicted_value_m2_s2.to_numpy();y=g.realized_value_m2_s2.to_numpy();rho=float(spearmanr(x,y).statistic) if np.std(x)>0 and np.std(y)>0 else None;sensitivity=np.sum((x>0)&(y>0))/max(1,np.sum(y>0));specificity=np.sum((x<=0)&(y<=0))/max(1,np.sum(y<=0));rows.append(dict(scope=prefix,method=method,n_designs=len(g),independent_groups=g.history.nunique(),rank_correlation=rho,prediction_MAE_m2_s2=np.mean(abs(x-y)),sign_accuracy=np.mean((x>0)==(y>0)),actual_positive_fraction=np.mean(y>0),always_use_accuracy=np.mean(y>0),balanced_sign_accuracy=(sensitivity+specificity)/2,negative_case_specificity=specificity if np.any(y<=0) else None,use_fraction=np.mean(x>0),false_accept_fraction=np.sum((x>0)&(y<=0))/max(1,np.sum(x>0)),false_reject_fraction=np.sum((x<=0)&(y>0))/max(1,np.sum(y>0)),groups_not_pixels=True))
  # Fixed probability-free equal-count calibration bins; no thresholds fitted to test errors.
  rank=g.predicted_value_m2_s2.rank(method='first');bins=pd.qcut(rank,min(5,len(g)),labels=False)
  for j,gg in g.groupby(bins):cal.append(dict(scope=prefix,method=method,bin=int(j),n=len(gg),predicted_mean=gg.predicted_value_m2_s2.mean(),realized_mean=gg.realized_value_m2_s2.mean(),realized_min=gg.realized_value_m2_s2.min(),realized_max=gg.realized_value_m2_s2.max()))
 keys=[k for k in ['history','kind','dx','revisit_s','budget','quality','alpha_case','method'] if k in d]
 for key,g in d.groupby(keys,dropna=False):
  selected=g.loc[g.predicted_value_m2_s2.idxmax()];used=selected.predicted_value_m2_s2>0;actual=float(selected.realized_value_m2_s2) if used else 0.;oracle=max(0.,float(g.realized_value_m2_s2.max()));regret.append(dict(scope=prefix,**dict(zip(keys,key if isinstance(key,tuple) else [key])),selected_strategy=selected.strategy if used else 'BACKGROUND',selected_realized_value=actual,oracle_realized_value=oracle,regret=oracle-actual,positive_value_rejected=bool(not used and oracle>0),selected_n_observations=int(selected.n_observations) if used else 0))
 return rows,cal,regret

def run():
 rows=[];cal=[];reg=[];common_engine=[]
 for name,prefix in [('predictive_observation_value.csv','exposed_city'),('lab_predictive_observation_value.csv','real_lab'),('final_independent_validation.csv','frozen_independent')]:
  p=OUT/'tables'/name
  if p.exists():
   a,b,c=summarize(p,prefix);rows+=a;cal+=b;reg+=c
   if prefix=='real_lab':
    for scope,exclude in [('real_lab_fusion_holdout',('CO',)),('real_lab_holdout_noCE',('CO','CE'))]:
     a,b,c=summarize(p,scope,exclude);rows+=a;cal+=b;reg+=c
   dd=pd.read_csv(p);dd=dd[dd.status=='EVALUATED'];keys=[k for k in ['history','kind','dx','revisit_s','budget','quality','alpha_case'] if k in dd]
   for kk,gg in dd.groupby(keys,dropna=False):
    engine=gg[gg.method=='V1'].set_index('strategy');oracle=max(0.,engine.realized_value_m2_s2.max())
    for method,vv in gg.groupby('method'):
     chosen=vv.loc[vv.predicted_value_m2_s2.idxmax()];used=chosen.predicted_value_m2_s2>0;real=float(engine.loc[chosen.strategy,'realized_value_m2_s2']) if used else 0.;common_engine.append(dict(scope=prefix,**dict(zip(keys,kk if isinstance(kk,tuple) else [kk])),scorer=method,common_update_engine='V1',selected_strategy=chosen.strategy if used else 'BACKGROUND',realized_value=real,oracle_value=oracle,regret=oracle-real,scope_note='scorer transfer ablation, not an assertion that V2 risk is calibrated for the V1 updater'))
 table(OUT/'tables/observation_value_calibration.csv',cal);table(OUT/'tables/observation_selection_regret.csv',reg);table(OUT/'tables/predictive_value_summary.csv',rows)
 table(OUT/'tables/common_engine_selection_ablation.csv',common_engine)
 # Pair strategies only inside the same forcing, background, noise, budget and method.
 p=OUT/'tables/mobile_static_factorial_comparison.csv';d=pd.read_csv(p);d=d[d.status=='EVALUATED'];keys=['history','kind','dx','revisit_s','budget','quality','method'];wide=d.pivot_table(index=keys,columns='strategy',values=['gain','EPE','n_observations','attempts']);records=[]
 for key,row in wide.iterrows():
  if ('gain','fixed') not in row or ('gain','moving') not in row:continue
  records.append(dict(**dict(zip(keys,key)),moving_minus_fixed_gain=row[('gain','moving')]-row[('gain','fixed')],fixed_n=row[('n_observations','fixed')],moving_n=row[('n_observations','moving')],budget_matched=key[4]=='attempts' or row[('n_observations','fixed')]==row[('n_observations','moving')],comparison='causal age diagnostics separate; this reconstruction is offline',no_hydrograph_error_type_confound=True))
 table(OUT/'tables/paired_mobile_static_effects.csv',records)
 # Hierarchical summaries avoid treating all designs as independent floods.
 summary=[]
 for name in ['predictive_observation_value.csv','lab_predictive_observation_value.csv','final_independent_validation.csv']:
  p=OUT/'tables'/name
  if not p.exists():continue
  q=pd.read_csv(p);q=q[q.status=='EVALUATED']
  for (history,method),gg in q.groupby(['history','method']):
   x=gg.predicted_value_m2_s2.to_numpy();y=gg.realized_value_m2_s2.to_numpy();summary.append(dict(source=name,history=history,method=method,n_designs=len(gg),rank_correlation=float(spearmanr(x,y).statistic) if x.std()>0 and y.std()>0 else None,prediction_MAE=np.mean(abs(x-y)),mean_realized_value=np.mean(y),mean_predicted_value=np.mean(x)))
 table(OUT/'tables/predictive_value_by_group.csv',summary)
 if (OUT/'tables/grid_value_metrics.csv').exists():
  g=pd.read_csv(OUT/'tables/grid_value_metrics.csv');g=g[g.status=='EVALUATED'];r=[]
  for keys,gg in g.groupby(['history','method']):
   for dx,q in gg.groupby('dx'):
    v=q.set_index('strategy');r.append(dict(history=keys[0],method=keys[1],dx=dx,fixed_EPE=v.loc['fixed','EPE'],moving_EPE=v.loc['moving','EPE'],fixed_gain=v.loc['fixed','gain'],moving_gain=v.loc['moving','gain'],moving_better=v.loc['moving','EPE']<v.loc['fixed','EPE'],target_definition='same coarse background-derived geographic positions, area/time weights; each mesh interpolation explicit',reference='C numerical, not event truth'))
  table(OUT/'tables/grid_robustness_paired_metrics.csv',r)
if __name__=='__main__':run()
