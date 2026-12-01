"""Physical error distributions and time-support comparison, not new pass thresholds."""
from .revised_common import *
import xarray as xr,shutil
def distribution(pred,ref,mask=None):
    p=np.asarray(pred);r=np.asarray(ref);valid=np.isfinite(p).all(-1)&np.isfinite(r).all(-1)
    if mask is not None:valid &=mask
    delta=p[valid]-r[valid];n=len(delta)
    if not n:return dict(n=0,epe_m_s=None,analysis_coverage=0.)
    error=np.linalg.norm(delta,axis=-1);ps=np.linalg.norm(p[valid],axis=-1);rs=np.linalg.norm(r[valid],axis=-1);nonzero=rs>1e-8;direction=nonzero&(ps>1e-8);angles=np.degrees(np.arccos(np.clip(np.sum(p[valid][direction]*r[valid][direction],axis=-1)/(ps[direction]*rs[direction]),-1,1)))
    out=dict(n=n,epe_m_s=float(error.mean()),u_mae_m_s=float(np.mean(abs(delta[:,0]))),v_mae_m_s=float(np.mean(abs(delta[:,1]))),u_rmse_m_s=float(np.sqrt(np.mean(delta[:,0]**2))),v_rmse_m_s=float(np.sqrt(np.mean(delta[:,1]**2))),mean_speed_bias_m_s=float(np.mean(ps-rs)),median_relative_magnitude_bias_percent=float(np.median((ps[nonzero]/rs[nonzero]-1)*100)) if nonzero.any() else None,direction_mean_deg=float(angles.mean()) if len(angles) else None,analysis_coverage=float(valid.mean()),reference_speed_mean_m_s=float(rs.mean()))
    for q in [.25,.5,.75,.9,.95,.99]:out[f'epe_q{int(q*100)}_m_s']=float(np.quantile(error,q))
    return out
def run():
    init_revised();rows=[];binned=[];bins=[0,.05,.1,.25,.5,1,2,np.inf]
    for p in sorted((OUT/'references').glob('bodart_fair_*.npz')):
        z=np.load(p);sel=z['test'];pred=z['prediction'][sel];ref=z['reference'][sel];name=p.stem
        for support,mask in [('own_valid',None)]+([('common_all_algorithms',z['common_mask'][sel])] if 'common_mask' in z else []):rows.append(dict(product=name,reference_type='C_CONDITIONAL_FIELD_I',support=support,**distribution(pred,ref,mask)))
        speed=np.linalg.norm(ref,axis=-1)
        for lo,hi in zip(bins[:-1],bins[1:]):binned.append(dict(product=name,reference_speed_low_m_s=lo,reference_speed_high_m_s=hi if np.isfinite(hi) else None,**distribution(pred,ref,(speed>=lo)&(speed<hi))))
    for path in sorted((REV/'velocity_fields').glob('*/*/window_60s.zarr')):
        ds=xr.open_zarr(path);name=path.parents[1].name;pred=ds.velocity.values[0]
        if name.startswith('wash'):
            z=np.load(OUT/'references'/f'{name}_v03_mean.npz');ref=z['reference'].reshape(-1,2);old=z['prediction'].reshape(-1,2)
        else:
            z=np.load(OUT/'references/liege_v03_mean_comparison.npz');ref=z['reference'];old=z['prediction']
        common=np.isfinite(pred).all(-1)&np.isfinite(old).all(-1)&np.isfinite(ref).all(-1)
        for method,p in [('revised_observed_intervals',pred),('historical80_support',old)]:
            for support,mask in [('own_valid',None),('common_old_new',common)]:rows.append(dict(product=name,method=method,reference_type='B_AUTHOR_VISUAL_MEAN',support=support,time_reference='same acquisition/steady condition; mean actual support differs and is reported',**distribution(p,ref,mask)))
        np.savez_compressed(REV/'references'/f'{name}_mean_support_comparison.npz',prediction=pred,historical80=old,reference=ref,common_mask=common,world_xy=np.c_[ds.world_x.values,ds.world_y.values])
    table(REV/'validation/physical_velocity_error_distributions.csv',rows);table(REV/'validation/velocity_error_by_speed.csv',binned)
    risk=pd.read_csv(OUT/'quality/quality_risk_coverage.csv').rename(columns={'test_risk':'legacy_1px_failure_fraction','test_epe':'physical_epe_m_s'});risk['interpretation']='synthetic historical regression; continuous physical error and coverage; no universal pass threshold';table(REV/'reports/risk_coverage_curves.csv',risk)
    source=pd.read_csv(OUT/'validation/perks_operator_averaging_sensitivity.csv') if (OUT/'validation/perks_operator_averaging_sensitivity.csv').exists() else pd.DataFrame()
    if not source.empty:table(REV/'validation/perks_operator_averaging_sensitivity.csv',source)
    print('REVISED_PHYSICAL_ERROR_DISTRIBUTIONS',len(rows),len(binned),flush=True)
if __name__=='__main__':run()
