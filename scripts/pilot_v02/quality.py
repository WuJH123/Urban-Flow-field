"""Reference-free scores calibrated on development, evaluated on held-out times."""
from .common import *
from .numerics import metrics
import xarray as xr

def run(cfg):
 rows=[];curves=[]
 for path in sorted((OUT/'velocity_fields').glob('01*_expanded/*/pairs.zarr')):
  ds=xr.open_zarr(path).load();raw=ds.raw_velocity.values;ref=ds.reference.values;valid=ds.valid.values;dev=ds.t_end.values<=2;test=ds.t_start.values>=2;roi=ds.analysis_domain.values;method=ds.attrs['method'];scale=ds.attrs['scale_m_per_pixel'];dt=(ds.t_end-ds.t_start).values[:,None,None]
  fb=ds.forward_backward_px.values;snr=ds.match_snr.values;disagree=ds.algorithm_disagreement_px.values;median=ds.normalized_median.values
  score=np.nan_to_num(fb,nan=50,posinf=50)+np.nan_to_num(disagree,nan=50)*.5
  if method=='openpiv':score+=2/np.maximum(np.nan_to_num(snr,nan=0),.01)+np.minimum(median,20)*.2
  score=np.nan_to_num(score,nan=100.,posinf=100.,neginf=100.)
  finite=np.isfinite(raw).all(-1)&np.isfinite(ref).all(-1)&roi
  cutoffs=np.unique(np.quantile(score[dev][finite[dev]],np.linspace(.05,1,20)))
  err=np.linalg.norm(raw-ref,axis=-1);failure=err*dt/scale>1
  candidates=[]
  for cutoff in cutoffs:
   mask=finite&(score<=cutoff);d=mask[dev];risk=float(failure[dev][d].mean()) if d.any() else None;coverage=float(d.sum()/max(finite[dev].sum(),1))
   if risk is not None and risk<=.1 and coverage>=.1:candidates.append((coverage,float(cutoff)))
   m=metrics(raw[test],ref[test],mask[test],roi);curves.append(dict(sequence=ds.attrs['sequence'],method=method,score_threshold=float(cutoff),development_failure_risk=risk,development_coverage=coverage,test_failure_risk=float(failure[test][mask[test]].mean()) if mask[test].any() else None,**m))
  selected=max(candidates)[1] if candidates else None
  enhanced=finite&(score<=selected) if selected is not None else np.zeros_like(finite)
  for label,mask in [('production_fixed_visual_rules',valid),('development_calibrated_abstention',enhanced)]:
   m=metrics(raw[test],ref[test],mask[test],roi);rows.append(dict(sequence=ds.attrs['sequence'],method=method,mask=label,selected_threshold=selected,development_calibration_status='CALIBRATED_ON_SAME_SIMULATION' if selected is not None else 'NO_THRESHOLD_MEETS_DEVELOPMENT_RISK',test_failure_risk=float(failure[test][mask[test]&finite[test]].mean()) if (mask[test]&finite[test]).any() else None,**m))
  np.savez_compressed(OUT/'uncertainty'/(ds.attrs['sequence']+'_'+method+'_quality.npz'),score=score,calibrated_mask=enhanced,production_mask=valid,reference=ref,prediction=raw,development=dev,test=test,failure_gt=failure,finite=finite,selected_threshold=np.nan if selected is None else selected)
 table(OUT/'uncertainty/risk_coverage.csv',curves);table(OUT/'uncertainty/quality_comparison.csv',rows)
 dump(OUT/'uncertainty/interpretation.json',dict(status='EMPIRICAL_SINGLE_SIMULATION_CALIBRATION',confidence_intervals_calibrated=False,reference_free_score='FB px + .5 algorithm disagreement px; PIV adds inverse SNR and normalized median',development_selection='max coverage with <=10% >1px failures and >=10% dev coverage; otherwise abstain',test_excluded_from_threshold_selection=True,transfer_to_real_water_not_validated=True,important='Cross-method disagreement is a warning, never independent physical truth. Empty calibrated masks explicitly mean abstention, not zero risk at full coverage.'))
