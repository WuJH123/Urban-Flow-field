"""Actual short-window simulation errors and support-threshold sensitivity."""
from .common import *
from .numerics import aggregate,metrics
import xarray as xr

def run(cfg):
 folder=OUT/'references/temporal_support';folder.mkdir(parents=True,exist_ok=True);rows=[]
 for p in sorted((OUT/'velocity_fields').glob('01*_expanded/*/pairs.zarr')):
  ds=xr.open_zarr(p).load();name=ds.attrs['sequence'];method=ds.attrs['method'];starts=ds.t_start.values;ends=ds.t_end.values;values=ds.velocity.values;reference=ds.reference.values;observed=np.isfinite(values).all(-1);ref_common=np.where(observed[...,None],reference,np.nan)
  for length in cfg['windows_s']:
   ws=np.arange(starts[0],ends[-1]-1e-9,length)
   for threshold in cfg['quality']['support_thresholds']:
    estimate=aggregate(starts,ends,values,ws,length,threshold);common=aggregate(starts,ends,ref_common,ws,length,threshold);full=aggregate(starts,ends,reference,ws,length,threshold);test=estimate['t_start']>=2
    stem=f'{name}_{method}_{length:g}s_support{threshold:g}';np.savez_compressed(folder/(stem+'.npz'),prediction=estimate['velocity'],reference_common=common['velocity'],reference_full=full['velocity'],support_fraction=estimate['support_fraction'],valid_duration_s=estimate['valid_duration_s'],t_start=estimate['t_start'],t_end=estimate['t_end'],held_out_window=test)
    for scope,selected in [('full_record_mixed_development_and_test',np.ones(len(ws),bool)),('held_out_windows_start_ge_2s',test)]:
     if not selected.any():rows.append(dict(sequence=name,method=method,window_s=length,support_threshold=threshold,scope=scope,n=0,epe=None,roi_coverage=None,windows=0,status='NO_HELD_OUT_WINDOW_DO_NOT_INVENT_ERROR',input_file='references/temporal_support/'+stem+'.npz'));continue
     for pairing,rv in [('matched_contributing_intervals',common['velocity']),('full_reference_window_support',full['velocity'])]:
      m=metrics(estimate['velocity'][selected],rv[selected],roi=ds.analysis_domain.values);m.update(sequence=name,method=method,window_s=length,support_threshold=threshold,scope=scope,reference_support=pairing,windows=int(selected.sum()),min_actual_window_s=float(np.min((estimate['t_end']-estimate['t_start'])[selected])),median_time_support=float(np.median(estimate['support_fraction'][selected])),status='CONDITIONAL_SYNTHETIC_REFERENCE_FIELD_I',input_file='references/temporal_support/'+stem+'.npz');rows.append(m)
 table(OUT/'validation/short_window_support_error.csv',rows)
 dump(OUT/'validation/short_window_protocol.json',dict(production_threshold=.8,sensitivity_thresholds=cfg['quality']['support_thresholds'],selection='production threshold frozen before held-out evaluation; no best-test-threshold selection',reference='simulation C, conditional forward field_i',support_comparisons=['same contributing intervals','all finite source reference intervals'],test_windows='only t_start>=2s; cross-boundary windows are not held-out evaluation',large_windows='may have no held-out window and are explicitly unevaluated',uncertainty='sensitivity, not calibrated confidence interval'))

if __name__=='__main__':run(yaml.safe_load((ROOT/'configs/pilot_v02.yaml').read_text(encoding='utf8')))
