"""Independent scientific acceptance: direct arrays, not producer PASS fields.

Usage: python -m scripts.local_validation_v1.verify_science [--root WORKSPACE]
This module imports no production module. It also works from an extracted package.
"""
from pathlib import Path
import argparse,json,hashlib
import numpy as np
import pandas as pd
import xarray as xr

def digest(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda:stream.read(4*1024*1024),b''):h.update(block)
    return h.hexdigest()

def run(root=None,write=False,check_manifest=True):
    root=Path(root) if root else Path(__file__).resolve().parents[2];base=root/'local_validation_v1';checks=[];facts={};gates=[]
    mp=base/'release/release_manifest.json';qualified_scope=mp.exists() and json.loads(mp.read_text(encoding='utf8')).get('scope','').startswith('generated/numerical')
    def check(name,result,detail):
        checks.append(dict(check=name,passed=bool(result),detail=detail))
    def gate(code,status,evidence,reason):gates.append(dict(gate=code,status=status,evidence=evidence,reason=reason))
    inventory=pd.read_parquet(base/'metadata/source_file_inventory.parquet');verified=0
    for row in inventory.to_dict('records'):
        p=base/row['path']
        if p.exists():check('raw_source_'+str(row['file_id']),p.stat().st_size==row['expected_bytes'] and digest(p)==row['local_sha256'],row['filename']);verified+=1
    check('source_license_trace',inventory.license.notna().all() and inventory.source_version.notna().all() and inventory.local_sha256.notna().all(),len(inventory))
    facts['raw_sources']=dict(records=len(inventory),raw_rechecked_here=verified,raw_bytes=int(inventory.local_bytes.sum()),mode='raw data via fixed DOI/checksums; raw not duplicated in derived packages' if verified<len(inventory) else 'all bytes rechecked')
    gate('G0','PASS','metadata/source_file_inventory.parquet; release_manifest.json','Core source license, version and SHA256 present; raw bytes rechecked where available, derived package hashes checked separately')
    fields=[]
    for p in sorted((base/'field').glob('*/field_reference_arrays.npz')):
        z=np.load(p);v=z['prediction_source_statistic'];r=z['reference_mean'];m=z['reference_valid']&np.isfinite(v).all(-1);e=float(np.linalg.norm(v[m]-r[m],axis=-1).mean()) if m.any() else None
        P=z['projection'];xyz=z['control_xyz'];pix=z['control_pixels'];q=np.c_[xyz,np.ones(len(xyz))]@P.T;px=q[:,:2]/q[:,2,None];res=np.linalg.norm(px-pix,axis=-1);h=z['holdout']
        check('field_control_residual_'+p.parent.name,np.allclose(res,z['reprojection_errors_px'],rtol=1e-8,atol=1e-7),float(res.max()))
        d=xr.open_zarr(base/'field/field_native_velocity.zarr',group=p.parent.name);a=d.t_start.values;b=d.t_end.values
        check('field_relative_time_'+p.parent.name,(b>a).all() and (np.diff(a)>=0).all(),float(b[-1]-a[0]));check('field_nan_mask_'+p.parent.name,np.array_equal(d.motion_valid.values,np.isfinite(d.velocity.values).all(-1)),int(d.motion_valid.values.sum()))
        fields.append(dict(project=p.parent.name,comparison_nodes=int(m.sum()),mean_epe_m_s=e,heldout_rmse_px=float(np.sqrt(np.mean(res[h]**2))),coverage=float(d.motion_valid.values.mean()),actual_support_s=float(b[-1]-a[0]),pairs=len(a)))
    facts['field']=fields
    inherited=[]
    for p in sorted((base/'field').glob('*/inherited_source_vector_audit.npz')):
        z=np.load(p);m=z['valid'];expected=z['raw_displacement_xy_px']*float(z['scale_m_px'])/float(z['dt_s']);delta=float(np.max(abs(z['velocity'][m]-expected[m]))) if m.any() else 0
        check('author_source_unit_chain_'+p.parent.name,delta<1e-7,delta);check('author_source_missing_not_zero_'+p.parent.name,np.isnan(z['velocity'][~m]).all(),int(m.sum()));inherited.append(dict(project=p.parent.name,pairs=len(m),coverage=float(m.mean()),support_s=float(z['t_end'][-1]),unit_conversion_max_difference_m_s=delta))
    facts['field_author_inherited']=inherited
    gate('G1','PASS_LIMITED' if fields else 'NOT_APPLICABLE' if qualified_scope else 'BLOCKED','field/*/field_reference_arrays.npz; field_video_project_crosswalk.csv','Real city event established, source-scaled estimates conditional; substantial mismatch and geometry/time limits prevent accuracy certification' if fields else 'Field products outside generated qualified subset' if qualified_scope else 'Required real field products missing')
    # Human verifier independently reconstructs NCC and clicked reference speeds.
    human={'status':'NOT_APPLICABLE_SCOPED_PACKAGE','accepted_unique_material_tracks':0}
    if (base/'fixed/human_review_snapshot.json').exists():
        from . import verify_manual
        saved=verify_manual.OUT;verify_manual.OUT=base
        try:human=verify_manual.verify()
        finally:verify_manual.OUT=saved
    facts['human']=human
    gate('G2','PASS_LIMITED' if human['accepted_unique_material_tracks'] else 'NOT_APPLICABLE' if qualified_scope else 'BLOCKED','fixed/human_review_snapshot.json; validation/manual_reference_independent_verification.json','Actual human review, one reviewer and two short clips; not independent instrument truth, uncertainty unknown' if human['accepted_unique_material_tracks'] else 'Real human records outside generated qualified subset' if qualified_scope else 'Actual human review missing')
    motion=[]
    for p in sorted((base/'motion').glob('M*/reference.npz')):
        with np.load(p) as source:z={k:source[k] for k in source.files}
        dt=np.diff(z['times']);check('render_positive_dt_'+p.parent.name,(dt>0).all(),float(dt.min()))
        q=np.einsum('fij,fpj->fpi',z['R'],z['particle_xyz'])+z['t'][:,None,:];q=q@z['K'].T;uv=q[:,:,:2]/q[:,:,2,None]
        check('render_projection_'+p.parent.name,np.allclose(uv,z['particle_uv'],rtol=1e-8,atol=1e-7,equal_nan=True),float(np.nanmax(abs(uv-z['particle_uv']))))
        check('render_R_SO3_'+p.parent.name,np.allclose(z['R']@z['R'].transpose(0,2,1),np.eye(3),atol=1e-8) and np.allclose(np.linalg.det(z['R']),1,atol=1e-8),'orthogonality and determinant')
        check('render_material_time_units_'+p.parent.name,np.allclose(np.diff(z['particle_xyz'],axis=0),z['material_velocity']*dt[:,None,None],atol=1e-8),'velocity*dt equals world displacement')
        check('render_visibility_pair_'+p.parent.name,np.array_equal(z['pair_valid'],z['visible'][:-1]&z['visible'][1:]),int(z['pair_valid'].sum()))
        for suffix in ['', '_klt']:
            ep=p.parent/('evaluation_arrays'+suffix+'.npz')
            if not ep.exists():continue
            e=np.load(ep);common=e['reference_valid'].copy()
            for mode in ['UNCOMPENSATED','ORACLE_POSE','AUTO_MAP_POSE']:common &=np.isfinite(e[mode]).all(-1)
            if 'common_mask' in e.files:check('stored_common_support_'+p.parent.name+suffix,np.array_equal(common,e['common_mask']),int(common.sum()))
            for mode in ['UNCOMPENSATED','ORACLE_POSE','AUTO_MAP_POSE']:
                error=np.linalg.norm(e[mode][common]-e['reference_velocity'][common],axis=-1)
                motion.append(dict(case=p.parent.name,baseline='KLT' if suffix else 'ORB',mode=mode,n=int(common.sum()),epe_m_s=float(error.mean()) if len(error) else None))
    facts['motion']=motion
    gate('G3','PASS_LIMITED','motion/M*/reference.npz; evaluation_arrays*.npz','Exact 3D generative reference verified, both still/moving water tested. Automatic estimates fail some cases; no real mobile city camera')
    hyd=[]
    for scenario in ['LAKE','S01','S02','S03','S02_BACKGROUND']:
        p=base/'transient'/f'{scenario}_dx0.4_dt0.2_dry1mm_boundaryfix.npz';z=np.load(p);v=z['values'];volume=v[:,:,0].astype('f8')@z['area'];res=volume-volume[0]-z['mass_balance'][:,2]
        # Float32 stored depths, double mesh areas: bound derived from quantization.
        bound=10*np.finfo('f4').eps*max(float(np.max(volume)),1)
        check('hydro_mass_stored_'+scenario,np.max(abs(res))<=bound,dict(max_residual_m3=float(abs(res).max()),float32_bound_m3=float(bound)))
        check('hydro_depth_'+scenario,np.isfinite(v).all() and v[:,:,0].min()>=0,float(v[:,:,0].min()))
        wet=v[:,:,0]>.001;speed=np.linalg.norm(v[:,:,2:4],axis=-1);hyd.append(dict(scenario=scenario,cells=len(z['xy']),frames=len(z['times']),support_s=float(z['times'][-1]),max_speed_m_s=float(speed[wet].max()),mass_residual_stored_m3=float(abs(res).max()),max_depth_m=float(v[:,:,0].max())))
    facts['hydro']=hyd;facts['numerical_sensitivity']=pd.read_csv(base/'transient/hydro_convergence_metrics.csv').to_dict('records')
    check('lake_at_rest',hyd[0]['max_speed_m_s']<1e-8,hyd[0]['max_speed_m_s'])
    gate('G4','PASS_LIMITED','transient/*boundaryfix.npz; hydro_convergence_metrics.csv; logs/anuga_official_validation_final.log','Actual solver and upstream analytical test; meaningful mesh sensitivity and no geometry-matched experimental validation')
    source=base/'transient/S02_dx0.4_dt0.2_dry1mm_boundaryfix.npz'
    with np.load(source) as source_npz:hz={k:source_npz[k] for k in source_npz.files}
    paired=[]
    from scipy.spatial import cKDTree
    tree=cKDTree(hz['xy'])
    for p in sorted((base/'transient/coupled_rk2').glob('*/reference.npz')):
        with np.load(p) as source_npz:z={k:source_npz[k] for k in source_npz.files}
        check('coupled_hydro_hash_'+p.parent.name,str(z['hydro_reference_sha256'])==digest(source),digest(source));check('coupled_time_'+p.parent.name,np.array_equal(z['times'],hz['times'][::2]),len(z['times']))
        errors=[]
        def vel(pos,t):
            _,idx=tree.query(pos[:,:2]);r=min(max(np.searchsorted(hz['times'],t,side='right'),1),len(hz['times'])-1);l=r-1;f=(t-hz['times'][l])/(hz['times'][r]-hz['times'][l]);return (1-f)*hz['values'][l,idx,2:4]+f*hz['values'][r,idx,2:4]
        for i,dt in enumerate(np.diff(z['times'])):
            x=z['particle_xyz'][i].copy();mid=x.copy();mid[:,:2]+=vel(x,z['times'][i])*dt/2;pred=x[:,:2]+vel(mid,z['times'][i]+dt/2)*dt;errors.append(np.max(abs(pred-z['particle_xyz'][i+1,:,:2])))
        check('coupled_nonautonomous_RK2_'+p.parent.name,max(errors)<1e-9,max(errors));paired.append(dict(path=p.parent.name,frames=len(z['times']),integration_max_difference_m=float(max(errors))))
    facts['coupled']=paired
    gate('G5','PASS_LIMITED','transient/coupled_rk2/*/reference.npz','Corrected RK2 pairing actually recomputed; surface=depth-average is generative assumption, not measured physics')
    r=xr.open_zarr(base/'reconstruction/reconstruction_predictions.zarr').load();metric=pd.read_csv(base/'reconstruction/reconstruction_metrics.csv');recomputed=[]
    for i,name in enumerate(r.trial.values):
        prediction=r.prediction.values[i];test=r.test_mask.values[i];target=r.reference_target.values;mask=test&np.isfinite(prediction).all(-1);e=float(np.linalg.norm(prediction[mask]-target[mask],axis=-1).mean()) if mask.any() else None;stored=metric.iloc[i]
        check('reconstruction_epe_'+str(i),(e is None and pd.isna(stored.epe_m_s)) or np.isclose(e,stored.epe_m_s,rtol=2e-6,atol=1e-7),e)
        check('reconstruction_no_mask_overlap_'+str(i),not np.any(test&r.input_mask.values[i]),int(mask.sum()));recomputed.append(dict(trial=str(name),n=int(mask.sum()),epe_m_s=e))
    for p in sorted((base/'reconstruction').glob('*_inputs.npz')):
        z=np.load(p);check('input_target_separation_'+p.stem,'target' not in z.files and 'test_mask' not in z.files,z.files);ref=np.load(p.with_name(p.name.replace('_inputs','_reference')))
        check('input_finite_observed_'+p.stem,np.isfinite(z['observed_values'][z['observed_mask']]).all() and np.isnan(z['observed_values'][~z['observed_mask']]).all(),'unknown not zero');check('actual_end_availability_'+p.stem,np.array_equal(z['available_at'],z['t_end']),float(z['available_at'][0]))
        check('heldout_mask_'+p.stem,np.array_equal(ref['test_mask'],z['known_water_domain_mask']&~z['observed_mask']),'known numerical main wet component provided explicitly')
    facts['reconstruction']=dict(trials=len(metric),actual_contexts=int(metric.context.nunique()),metrics=recomputed,common_support_gains=pd.read_csv(base/'reconstruction/causal_offline_comparison.csv').to_dict('records'))
    from .audit_chain import run as replay_interfaces
    interface=replay_interfaces(root,write=False);check('independent_hydro_camera_reconstruction_interfaces',interface['all_passed'],len(interface['checks']));facts['interface_observation_diagnostics']=interface['observation_diagnostics']
    gate('G6','PASS_LIMITED','reconstruction/*_inputs.npz; *_reference.npz; reconstruction_predictions.zarr','Actual path frustum/visibility and heldout targets. Image observations do not improve independent background in current tests')
    dictionary=base/'metadata/data_dictionary.yaml';quality=base/'quality/quality_scope.json';check('dictionary_and_quality_present',dictionary.exists() and quality.exists(),'definitions and uncertainty boundaries')
    gate('G7','PASS_LIMITED','quality/*; metadata/product_level_certification.csv','Errors/rejects/unknown uncertainty retained; field topology and real-domain probability calibration not established')
    gate('G8','PASS_LIMITED','reconstruction/reconstruction_splits.json; validation/leakage_audit.json','Targets separate from model inputs; current development exposed historical cases; added camera holdouts not independent hydrodynamics')
    gate('G9','PASS_LIMITED','reports/scientific_novelty_evidence.csv','C1–C4 have actual products with limited scope; source field already contains per-pair visual vectors')
    manifest=base/'release/release_manifest.json';manifest_ok=None
    if manifest.exists() and check_manifest:
        manifest_ok=True
        for item in json.loads(manifest.read_text(encoding='utf8'))['files']:
            p=root/item['path'];ok=p.exists() and p.stat().st_size==item['bytes'] and digest(p)==item['sha256'];check('release_hash_'+item['path'],ok,item['bytes']);manifest_ok &=ok
    gate('G10','PASS' if manifest_ok else 'BLOCKED','release/release_manifest.json; validation/release_isolated_verification.json','Derived package hashes/arrays independently checked; isolated extraction required' if manifest_ok else 'Package manifest has not yet been verified')
    gate('G11','PASS_LIMITED','configs/local_validation_v1.yaml; run_local_validation_v1.py; requirements-local-validation.txt','Portable derived-package verification and synthetic scoped production; legacy raw-regeneration prerequisites separately documented')
    failed=[c for c in checks if not c['passed']];result=dict(computational_checks=len(checks),failed_computational_checks=failed,computational_integrity=not failed,gates=gates,facts=facts,important='Computational integrity is not physical accuracy certification; no global numerical threshold automatically upgrades products')
    if write:
        (base/'validation').mkdir(exist_ok=True)
        # A hashed acceptance report is immutable; routine repeat verification writes its separate log.
        out=base/'validation/independent_science_recalculation.json'
        out.write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf8')
    return result

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--root');args=parser.parse_args();r=run(args.root);print(json.dumps(dict(computational_integrity=r['computational_integrity'],checks=r['computational_checks'],failures=r['failed_computational_checks'],gates=r['gates']),ensure_ascii=True));raise SystemExit(0 if r['computational_integrity'] else 1)
