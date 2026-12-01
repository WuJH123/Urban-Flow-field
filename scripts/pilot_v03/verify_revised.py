"""Independent revised-protocol checks. No production function imports."""
from pathlib import Path
import json,hashlib,sys
import numpy as np,pandas as pd,xarray as xr,yaml
def sha(p):
    h=hashlib.sha256()
    with Path(p).open('rb') as f:
        for b in iter(lambda:f.read(8*1024*1024),b''):h.update(b)
    return h.hexdigest()
def verify(root,manifest=False):
    root=Path(root);rev=root/'revised';fail=[];checks=0;details=[]
    def check(ok,label):
        nonlocal checks
        checks+=1
        if not ok:fail.append(label)
    if manifest:
        records=json.loads((root/'release_manifest.json').read_text(encoding='utf8'))['files'];names={r['path'] for r in records};actual={p.relative_to(root).as_posix() for p in root.rglob('*') if p.is_file()};check(actual==names|{'release_manifest.json'},'exact member set')
        for r in records:
            p=(root/r['path']).resolve();check(p.is_relative_to(root.resolve()) and p.exists() and p.stat().st_size==r['bytes'] and sha(p)==r['sha256'],'manifest '+r['path'])
    for p in sorted((rev/'velocity_fields').glob('*/*/window_1s.zarr')):
        name=p.parents[1].name
        if name.startswith('wash'):
            ds=xr.open_zarr(root/'velocity_fields'/name/'deformation_piv/pairs.zarr');v=ds.velocity.values.reshape(len(ds.time),-1,2);starts=ds.t_start.values;ends=ds.t_end.values;check(np.allclose(ds.raw_velocity.values,ds.displacement.values*.001/(ends-starts)[:,None,None,None],equal_nan=True,rtol=1e-5,atol=1e-6),'native source unit conversion '+name);check(np.allclose(ds.world_x.values,(ds.pixel_x.values+1)*.001) and np.allclose(ds.world_y.values,(ds.pixel_y.values+1)*.001),'W-A coordinates '+name)
        else:
            z=np.load(root/'velocity_fields/liege_BU_P1_A1/fudaa_source_ncc/pairs.npz');v=z['velocity'];starts=z['t_start'];ends=z['t_end'];expected=np.stack([-z['displacement'][...,1],z['displacement'][...,0]],-1)*.001/(ends-starts)[:,None,None];check(np.allclose(expected,z['raw_velocity'],equal_nan=True,rtol=1e-5,atol=1e-6),'Liege native axes and units')
        check(np.all(ends>starts) and np.allclose(ends-starts,.04),'reliable source relative timing '+name)
        # Recompute full-record ACF/effectiveN from native values, without production helpers.
        vv=v.astype(float);good=np.isfinite(vv).all(-1);weights=(ends-starts)[:,None];duration=(weights*good).sum(0);mu=np.divide((weights[...,None]*np.where(good[...,None],vv,0)).sum(0),duration[:,None],out=np.full(vv.shape[1:],np.nan),where=duration[:,None]>0);delta=np.where(good[...,None],vv-mu,0);var=np.divide((weights[...,None]*good[...,None]*delta**2).sum(0),duration[:,None],out=np.full_like(mu,np.nan),where=duration[:,None]>0);sumpositive=np.zeros_like(mu);alive=np.ones_like(mu,bool);seen=np.zeros_like(mu,int);count=good.sum(0);acf=[]
        for lag in range(1,min(25,len(vv)-1)+1):
            pair=good[:-lag]&good[lag:];number=pair.sum(0);cov=np.divide(np.where(pair[...,None],delta[:-lag]*delta[lag:],0).sum(0),number[:,None],out=np.full_like(mu,np.nan),where=number[:,None]>0);rho=np.divide(cov,var,out=np.full_like(mu,np.nan),where=var>1e-20);rho=np.clip(rho,-1,1);valid=(number[:,None]>=4)&(count[:,None]>=8)&np.isfinite(rho);acf.append(np.where(valid,rho,np.nan));sumpositive+=np.where(alive&valid&(rho>0),rho,0);seen+=valid;alive&=~(valid&(rho<=0))
        kish=np.divide(duration**2,((weights*good)**2).sum(0),out=np.zeros_like(duration),where=((weights*good)**2).sum(0)>0);effective=np.minimum(np.maximum(kish[:,None]/(1+2*sumpositive),1),count[:,None]);effective[(seen==0)|(count[:,None]<8)|(~np.isfinite(var))|(var<=1e-20)]=np.nan;samplevar=np.divide(var*kish[:,None],kish[:,None]-1,out=np.full_like(var,np.nan),where=kish[:,None]>1);se=np.sqrt(samplevar/effective);record=np.load(rev/'uncertainty'/f'{name}_record_acf.npz');check(np.allclose(np.asarray(acf),record['autocorrelation'],equal_nan=True,atol=3e-6,rtol=3e-5),'independent ACF '+name);check(np.allclose(effective,record['effective_sample_size'],equal_nan=True,atol=3e-5,rtol=3e-5),'independent effective samples '+name);check(np.allclose(se,record['mean_random_se_m_s'],equal_nan=True,atol=3e-6,rtol=3e-5),'independent conditional random SE '+name)
        for length in [.5,1,2,5,10,60]:
            out=xr.open_zarr(p.parent/f'window_{length:g}s.zarr');values=out.velocity.values;support=out.time_support_fraction.values;gaps=out.sampling_gap_max_s.values;neffs=out.effective_sample_size.values;uncertainty=out.velocity_uncertainty_m_s.values
            check(out.attrs['universal_support_filter']==False,'no uniform80 filter '+name)
            for j,(left,right) in enumerate(zip(out.t_start.values,out.t_end.values)):
                ids=np.flatnonzero((ends>left+1e-10)&(starts<right-1e-10));w=(np.minimum(ends[ids],right)-np.maximum(starts[ids],left))[:,None];valid=np.isfinite(v[ids]).all(-1);duration=(w*valid).sum(0);mean=np.divide((w[...,None]*np.where(valid[...,None],v[ids],0)).sum(0),duration[:,None],out=np.full(v.shape[1:],np.nan),where=duration[:,None]>0);fraction=np.minimum(duration/(right-left),1);check(np.allclose(mean,values[j],equal_nan=True,rtol=3e-5,atol=3e-6),'observed support mean '+name+str(length)+':'+str(j));check(np.allclose(fraction,support[j],atol=3e-6),'actual support '+name+str(length)+':'+str(j));check(np.array_equal(np.isfinite(values[j]).all(-1),duration>0),'low support retained and missing not zero '+name)
                current=np.zeros(v.shape[1]);gap=np.zeros_like(current)
                for k in range(len(ids)):current=np.where(valid[k],0,current+w[k]);gap=np.maximum(gap,current)
                check(np.allclose(gap,gaps[j],atol=3e-6),'max real sampling gap '+name);neff=neffs[j];count=valid.sum(0);check(np.all((~np.isfinite(neff))|((neff>=1-1e-6)&(neff<=count[:,None]+1e-6))),'effective N bounds '+name);check(np.isnan(uncertainty[j]).all(),'unknown total uncertainty not fabricated '+name)
            full=np.isfinite(values).all(-1);details.append(dict(sequence=name,window_s=length,finite_vectors=int(full.sum()),analysis_vectors=int(full.size),coverage=float(full.mean()),low_support_retained=int((full&(support<.8-1e-8)).sum())))
    # MC propagated dispersions directly recomputed; not treated as calibrated intervals.
    for row in pd.read_csv(rev/'reports/geometry_uncertainty_budget.csv').itertuples():
        sd=float(row.scenario.split('sd')[-1]);prefix='washtreet_WB' if row.source=='WASHTREET_W_B' else 'liege';z=np.load(rev/'calibration'/f'{prefix}_geometry_sensitivity_sd{sd:g}.npz');v=z['bootstrap_velocity'];base=z['baseline_velocity'];quant=float(np.quantile(np.linalg.norm(v-base,axis=-1),.95));check(np.isclose(quant,row.velocity_sensitivity_p95_m_s,rtol=1e-4,atol=1e-7),'MC actual velocity sensitivity '+row.scenario+row.source);check(not bool(z['calibrated_probability']),'MC not falsely calibrated')
    sparse=pd.read_csv(rev/'reconstruction/sparse_final_metrics.csv');contexts={}
    for row in sparse.itertuples():
        z=np.load(rev/row.prediction_file);obs=z['observed_mask'];test=z['test_mask'];finite=np.isfinite(z['prediction']).all(-1)&np.isfinite(z['target']).all(-1)&test;n=int(finite.sum());epe=float(np.linalg.norm(z['prediction'][finite]-z['target'][finite],axis=-1).mean()) if n else None;check(n==row.n and ((epe is None and pd.isna(row.epe)) or (epe is not None and np.isclose(epe,row.epe,rtol=1e-5,atol=1e-6))),'revised sparse metric '+row.prediction_file);check(not (obs&test).any() and np.isnan(z['observed_values'][~obs]).all(),'no hidden target leakage '+row.prediction_file)
        if row.context not in contexts:contexts[row.context]=dict(np.load(rev/'reconstruction'/(row.context+'_context.npz')))
        c=contexts[row.context];check(float(np.max(c['development_end']))<=float(np.min(c['test_start']))+1e-8,'temporal development separation')
        if not row.context.startswith('bodart'):check(float(np.max(c['development_end']))<float(np.min(c['test_start']))-1e-3,'real source-frame guard')
        vals=c['development_values'];f=np.isfinite(vals);n=f.sum(0);hist=np.divide(np.where(f,vals,0).sum(0),n,out=np.full(vals.shape[1:],np.nan),where=n>0);check(np.allclose(hist,c['history'],equal_nan=True,atol=1e-6),'history rebuilt only from dev')
    table=pd.read_csv(rev/'reports/product_level_certification.csv');check(not table.certification_level.isin(['V2','V3']).any(),'no unsupported higher grade');tiber=table[table.product_id=='perks_Tiber_challenge'].iloc[0];check(tiber.certification_level=='Q' and not bool(tiber.metric_velocity_authorized),'Tiber not physical velocity');q=np.load(root/tiber.path);check('velocity' not in q and 'displacement_px' in q and not bool(q['metric_velocity_certified']),'challenge only frame displacement')
    eligible=table[table.production_eligible];conditional=eligible[eligible.certification_level=='V1'];has_city=conditional.source.isin(['WASHTREET','Liege']).any();decision='GO_LIMITED' if not fail and has_city and len(eligible)>0 else 'GO_CONDITIONAL';return dict(engineering_status='PASS' if not fail else 'FAIL',checks=checks,failures=fail,decision=decision,production_authorized=bool(decision=='GO_LIMITED'),authorized_scope=eligible[['product_id','certification_level','allowed_use','excluded_use']].to_dict('records'),publication_readiness='LIMITED_SCOPE_DATA_READY_FOR_SCALING; fullarchive/DataDescriptor still required',V2_V3_supported=False,temporal_details=details,sparse_trials=len(sparse),reason='Physical provenance/time/units and reuse evidence evaluated by product scope; numerical targets are diagnostics, not global vetoes; no full production performed')
if __name__=='__main__':
    root=Path(sys.argv[1]);r=verify(root,manifest=(root/'release_manifest.json').exists());print(json.dumps(r,ensure_ascii=True,allow_nan=False));sys.exit(0 if r['engineering_status']=='PASS' else 1)
