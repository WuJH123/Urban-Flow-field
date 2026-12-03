from .common import *
def run():
 import shutil
 dest=OUT/'references/bfh';dest.mkdir(parents=True,exist_ok=True)
 for phi in [0,50,100]:
  name=f'Phi{phi}_Inflow_Outflow_and_Stage_Hydrographs_HLSS.tab';shutil.copy2(ROOT/'local_validation_v1/sources/experiment'/name,dest/name)
 rows=[];coverage=[]
 for phi in [0,50,100]:
  raw=pd.read_csv(ROOT/f'local_validation_v1/sources/experiment/Phi{phi}_Inflow_Outflow_and_Stage_Hydrographs_HLSS.tab',sep=';',skiprows=2,header=None).apply(pd.to_numeric,errors='coerce');u=pd.read_csv(ROOT/f'local_validation_v1/sources/experiment/Phi{phi}_U_InflowHydrograph_HLSS.tab',sep=';',skiprows=2,header=None).apply(pd.to_numeric,errors='coerce')
  for loc in [0,1]:
   g=u[u[loc+1].notna()];sample=g.iloc[::50];coverage.append(dict(phi=phi,location=loc,source_rows=len(g),prespecified_2s_targets=len(sample),raw_first_s=g[0].min(),raw_last_s=g[0].max(),target_first_s=sample[0].min(),target_last_s=sample[0].max(),trailing_center_gap_s=g[0].max()-sample[0].max(),scope='every50th actual0.04s row; 2s averaging supports overlap heavily in raw table; all retained targets modeled, no claims of all rows as independent measurements'))
  for tail in ['zero','hold']:
   z=load(OUT/f'experiments/real/bfh_models/Phi{phi}_{tail}.npz');t=raw[0].to_numpy();peak=float(raw.loc[raw[1].idxmax(),0]);records=[]
   for j in range(11):records.append((f'h_gauge{j}',raw[j+6].to_numpy()/1000,z['depth'][:,j],'m'))
   for j in range(4):records.append((f'Qout{j+1}',raw[j+2].to_numpy()/1000,z['Qout'][:,j],'m3/s'))
   for quantity,ref,pred,unit in records:
    ok=np.isfinite(t)&np.isfinite(ref)&(t>=z['times'][0])&(t<=z['times'][-1]);idx=np.flatnonzero(ok)[::50]
    for phase,phase_mask in [('full',np.ones(len(idx),bool)),('rising',t[idx]<peak-10),('peak',abs(t[idx]-peak)<=10),('recession',t[idx]>peak+10)]:
     ii=idx[phase_mask]
     if not len(ii):continue
     p=np.interp(t[ii],z['times'],pred);err=p-ref[ii];scale=np.sqrt(np.mean(ref[ii]**2));rows.append(dict(phi=phi,tail=tail,quantity=quantity,unit=unit,phase=phase,n=len(ii),MAE=np.mean(abs(err)),RMSE=np.sqrt(np.mean(err**2)),reference_RMS=scale,normalized_RMSE=np.sqrt(np.mean(err**2))/max(scale,1e-10),scope='independent h/Q instrument comparison of background only; no claim velocity updates improve h or Q'))
 table(OUT/'tables/full_BFH_hQ_background_validation.csv',rows);table(OUT/'tables/velocity_source_coverage.csv',coverage)
 d=pd.read_csv(OUT/'tables/lab_predictive_observation_value.csv');r=[]
 for (history,strategy,method),g in d.groupby(['history','strategy','method']):
  lo=g.realized_value_m2_s2.min();hi=g.realized_value_m2_s2.max();r.append(dict(layout=history,strategy=strategy,method=method,realized_min_across_alpha=lo,realized_max_across_alpha=hi,predicted_min=g.predicted_value_m2_s2.min(),predicted_max=g.predicted_value_m2_s2.max(),conversion_sign_status='POSITIVE_ALL_SCENARIOS' if lo>0 else 'NEGATIVE_ALL_SCENARIOS' if hi<0 else 'SIGN_DEPENDS_ON_CONVERSION',not_a_physical_probability=True))
 table(OUT/'tables/conversion_robust_value_signs.csv',r)
 rows=[]
 for p in (OUT/'experiments/value').glob('H*.npz'):
  z=load(p);w=z['weights'];water=z['reference_depth']>.001;fraction=float(np.sum(w[~water])/np.sum(w));base,_=errors(z['background'],z['reference'],w*water)
  for method in ['V0','V1','V2']:
   e,_=errors(z[method],z['reference'],w*water);rows.append(dict(array_file=p.relative_to(OUT).as_posix(),method=method,reference_dry_weight_fraction=fraction,secondary_common_wet_EPE=e,secondary_common_wet_gain=1-e/base,scope='reference wet mask used only for secondary evaluation; main prediction/decision remains frozen background support; no post-test rule selection'))
 table(OUT/'tables/conditional_numerical_support_audit.csv',rows)
 ages=pd.read_csv(OUT/'tables/observation_age_response.csv');decomposition=[]
 for row in ages.itertuples():
  z=load(OUT/row.array_file);w=z['weights']/z['weights'].sum();increment=z[row.method]-z['background'];needed=z['reference']-z['background'];dot=np.sum(w*np.sum(increment*needed,axis=-1));energy=np.sum(w*np.sum(increment**2,axis=-1));needed_energy=np.sum(w*np.sum(needed**2,axis=-1));decomposition.append(dict(history=row.history,strategy=row.strategy,target_time_s=row.target_time_s,age_s=row.age_s,method=row.method,weighted_alignment=dot/max(np.sqrt(energy*needed_energy),1e-20),cross_term_m2_s2=dot,update_energy_half_m2_s2=energy/2,identity_realized_value_m2_s2=dot-energy/2,reported_realized_value_m2_s2=row.realized_value_m2_s2,scope='post-evaluation numerical residual alignment, never an input to observation selection'))
 table(OUT/'tables/age_response_decomposition.csv',decomposition)
 # Avoid interpreting heavy source-frame overlap or many alpha cases as independent events.
 dump(OUT/'metadata/measurement_support_scope.json',dict(full_support='all prespecified source-valid2s-thinned velocity targets over full original observation period; not all raw0.04s rows or unknown water domain',BFH_missing_forcing='below-meter-range leading/trailing missing values: zero/hold conditional continuations, never labeled measured',LIEGE='steady visual means from separate views, source-missing values excluded; CE not uniquely registered',city='selected fixed geographic state locations, native coarse area × endpoint-corrected time weights, background wet support; numerical dry velocity0 is a state convention not observed zero water velocity',prediction_timing='truth-free after acquisition and before assimilation, conditional on available image quality; not prediction of unknown future image quality or field vehicle route safety'))
if __name__=='__main__':run()
