"""P01 independent reads of native arrays, original controls and package bytes."""
from .common import *
import xarray as xr,zipfile,shutil,ast
def error(p,r,m=None):
    p=np.asarray(p);r=np.asarray(r);ok=np.isfinite(p).all(-1)&np.isfinite(r).all(-1)
    if m is not None:ok &= m
    n=int(ok.sum());sp=np.linalg.norm(p[ok],axis=-1);sr=np.linalg.norm(r[ok],axis=-1);delta=p[ok]-r[ok];nz=sr>1e-8
    return dict(n=n,epe=float(np.linalg.norm(delta,axis=-1).mean()) if n else None,coverage=float(ok.mean()),median_bias_percent=float(np.median((sp[nz]/sr[nz]-1)*100)) if nz.any() else None,relative_vector_error=float(np.linalg.norm(delta,axis=-1).mean()/sr.mean()) if n and sr.mean()>1e-8 else None,direction_deg=float(np.degrees(np.arccos(np.clip(np.sum(p[ok]*r[ok],-1)/np.maximum(sp*sr,1e-20),-1,1)))[(sp>1e-8)&nz].mean()) if ((sp>1e-8)&nz).any() else None)
def run():
    init();results={};rows=[];folder=OUT/'references/v02';folder.mkdir(exist_ok=True)
    # Read every v0.2 implementation and requested report as provenance, not as numeric truth.
    sources=list((ROOT/'scripts/pilot_v02').glob('*.py'));index=[]
    requested=['README.md','docs/research_framework_zh.md','docs/pilot_v02_usage_zh.md','configs/pilot_v02.yaml','run_pilot_v02.py']
    for p in sources+[ROOT/p for p in requested]+list((OLD/'reports').glob('*')):
        if p.is_file():
            text=p.read_text(encoding='utf-8-sig');index.append(dict(path=p.relative_to(ROOT).as_posix(),bytes=len(text.encode('utf8')),sha256=sha(p),definitions=[n.name for n in ast.walk(ast.parse(text)) if isinstance(n,(ast.FunctionDef,ast.ClassDef))] if p.suffix=='.py' else None))
    dump(OUT/'audit/source_review_inventory.json',index)
    for case in ['01_particles','01_mesh']:
        p=OLD/'references/bodart_source_baseline'/(case+'.npz');z=dict(np.load(p));t=z['t_start']>=2;m=error(z['prediction'][t],z['reference'][t],z['valid'][t]);dt=(z['t_end']-z['t_start'])[t];e=np.linalg.norm(z['prediction'][t]-z['reference'][t],axis=-1);ok=z['valid'][t]&np.isfinite(e);m['ee_under_1px']=float((e[ok]*np.broadcast_to(dt[:,None],e.shape)[ok]/z['scale_m_per_pixel']<1).mean());results[case+'_NCC']=m;shutil.copy2(p,folder/p.name)
    p=OLD/'references/temporal_support/01_particles_expanded_openpiv_1s_support0.8.npz';z=dict(np.load(p));sel=z['held_out_window'];results['particle_1s']=error(z['prediction'][sel],z['reference_common'][sel]);shutil.copy2(p,folder/'particle_1s.npz')
    for p in sorted((OLD/'velocity_fields').glob('washtreet*/*/pairs.zarr')):
        ds=xr.open_zarr(p);valid=ds.valid.values;fb=ds.forward_backward_px.values
        rows.append(dict(product=p.relative_to(OLD).as_posix(),level='pairs',coverage=float(valid.mean()),fb_nonfinite_fraction=float((~np.isfinite(fb)).mean()),pairs=len(ds.time),actual_support_s=float(ds.t_end.values[-1]-ds.t_start.values[0])))
        for w in cfg()['windows_s']:
            ad=xr.open_zarr(p.parent/f'window_{w:g}s.zarr');rows.append(dict(product=p.relative_to(OLD).as_posix(),level=f'{w:g}s',coverage=float(np.isfinite(ad.velocity.values).all(-1).mean()),pairs=len(ad.time),actual_support_s=float(ad.t_end.values[-1]-ad.t_start.values[0])))
    table(OUT/'audit/v02_time_coverage.csv',rows)
    for method in ['openpiv','farneback']:
        p=OLD/'references/liege'/(method+'_mean_comparison.npz');z=dict(np.load(p));results['liege_'+method]=error(z['prediction'],z['reference'],z['valid']);shutil.copy2(p,folder/('liege_'+p.name))
    metrics=pd.read_csv(OLD/'reconstruction/sparse_metrics.csv');rr=[]
    for row in metrics.groupby(['context','task','method'],sort=False).head(1).itertuples():
        c=np.load(OLD/'reconstruction'/(row.context+'_context.npz'));stem=f'{row.context}_{row.seed}_{row.target_retention:g}_{row.task}';mask=np.load(OLD/'reconstruction'/(stem+'_mask.npz'));pred=np.load(OLD/row.prediction_file)['prediction'];m=error(pred,c['reference'],mask['holdout']);rr.append(dict(context=row.context,task=row.task,method=row.method,recomputed_epe=m['epe'],reported_epe=None if pd.isna(row.epe) else row.epe,equal=bool((m['epe'] is None and pd.isna(row.epe)) or (m['epe'] is not None and np.isclose(m['epe'],row.epe,rtol=1e-5)))))
    table(OUT/'audit/v02_sparse_recalculation.csv',rr)
    with zipfile.ZipFile(OLD/'HydroFlow-Bench-v0.2-candidate.zip') as z:
        manifest=json.loads(z.read('release_manifest.json'));checks=[]
        for f in manifest['files']:
            checks.append(hashlib.sha256(z.read(f['path'])).hexdigest()==f['sha256'])
        results['zip']=dict(members=len(z.namelist()),hashed=len(checks),all_hashes_match=all(checks),sha256=sha(OLD/'HydroFlow-Bench-v0.2-candidate.zip'))
    dump(OUT/'audit/v02_independent_audit.json',dict(results=results,sparse_recomputed=len(rr),sparse_all_match=all(r['equal'] for r in rr),historical_results_not_used_as_numeric_inputs=True))
    issues=[('geometry_valid','CODE_ERROR','production.py defines ROI & finite raw velocity, not certified geometry; v03 replaces semantic field'),('water domain','DATA_LIMITATION','rectangular ROI; source water/obstacle identity not independently verified'),('FB boundary','CODE_ERROR','backward queries leave coarse grid; NaN conflates boundary with match failure; halo and separate flags'),('PIV coverage','METHOD_MISMATCH','single64 nooverlap differs from two-pass half-window50%'),('time aggregation','NO_ISSUE','v02 stride1 intervals disjoint; overlapping multi-stride would double count without v03 union'),('reference transpose','NO_ISSUE','author64x181 transpose and one-based coordinate relation explicit'),('sensor physical quantity','DATA_LIMITATION','Leitao/USGS geometry clock footprint unresolved; not adjusted'),('development test','NO_ISSUE','history uses development only; v02 test now historical regression'),('WASHTREET mean window','DATA_LIMITATION','same experiment but original exact cropped mean interval unanchored'),('perspective surface','NOT_IDENTIFIABLE','mean Z does not define dense instantaneous moving water'),('Liège camera','METHOD_MISMATCH','linearDLT with uncalibrated lens vs source Fudaa photogrammetry'),('real short window truth','DATA_LIMITATION','independent human trajectories absent; software cannot replace annotation')]
    table(OUT/'audit/v02_issue_root_cause_matrix.csv',[dict(issue=a,classification=b,diagnosis=c) for a,b,c in issues])
    print('P01_AUDIT',results,flush=True)
if __name__=='__main__':run()
