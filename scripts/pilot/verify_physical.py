from .pipeline import *
from .io import sha256

def verify_physical(cfg):
    checks=[]
    def check(name,value):checks.append(dict(check=name,passed=bool(value)))
    freeze=json.loads((OUT/'metadata/frozen_inputs.json').read_text())
    check('frozen_configuration_matches',freeze['configuration']==cfg)
    for item in freeze['inputs']:check('source_sha256:'+item['path'],sha256(ROOT/item['path'])==item['sha256'])
    dedup=json.loads((OUT/'references/reference_deduplication.json').read_text())
    check('reference_deduplication',dedup['source_records']==400 and dedup['unique_fields']==200 and dedup['independent_simulations']==1)
    for path in (OUT/'velocity_fields').rglob('pairs.zarr'):
        ds=xr.open_zarr(path).load();good=ds.valid.values
        check(str(path.parent.relative_to(OUT))+'_nonempty',ds.sizes['time']>0)
        check(str(path.parent.relative_to(OUT))+'_invalid_remains_nan',np.isnan(ds.velocity.values[~good]).all())
        check(str(path.parent.relative_to(OUT))+'_positive_time_support',np.all(ds.t_end.values>ds.t_start.values))
        check(str(path.parent.relative_to(OUT))+'_units',ds.attrs['velocity_units']==('px/s' if ds.attrs.get('physical_scale_available',True) is False else 'm/s'))
    # Verify images actually used for measurement against same-decode audit rows.
    for path in (OUT/'metadata/analysis_decode').glob('*.parquet'):
        source=OUT/'metadata/timelines'/path.name
        if not source.exists():continue
        analysis=pd.read_parquet(path);audit=pd.read_parquet(source).set_index('decoded_index')
        merged=analysis.merge(audit[['pts','image_sha256']],left_on='decoded_index',right_index=True,how='left',suffixes=('','_audit'))
        check(path.stem+'_PTS_image_binding',bool(((merged.image_sha256==merged.image_sha256_audit)&(merged.pts.fillna(-1)==merged.pts_audit.fillna(-1))).all()))
    for path in (OUT/'reconstruction').glob('*.npz'):
        data=np.load(path)
        check(path.stem+'_holdout_disjoint',not (data['observed_mask']&data['holdout_mask']).any())
        check(path.stem+'_unobserved_input_nan',np.isnan(data['input_values'][~data['observed_mask']]).all())
    for path in (OUT/'velocity_fields').rglob('velocity_*s.zarr'):
        field=xr.open_zarr(path);pair=xr.open_zarr(path.parent/'pairs.zarr')
        check(path.parent.parent.name+'_'+path.name+'_explicit_window_support',('t_start' in field and 't_end' in field) and bool((field.t_end.values<=float(pair.t_end.max())+1e-8).all()))
    sparse=pd.read_csv(OUT/'reconstruction/sparse_metrics.csv');check('96_sparse_experiments',len(sparse)==96)
    city=json.loads((OUT/'validation/leitao_physical_report.json').read_text());check('no_radar_circular_calibration',not city['radar_scale_fit_used'] and not city['clock_offset_fitted'])
    check('city_metric_gate_blocked',city['status']=='BLOCKED')
    for path in (OUT/'native_vectors').glob('*pixel_motion.parquet'):
        d=pd.read_parquet(path);check(path.stem+'_no_false_metric_units',not d.metric_units_available.any())
    for name in ['physical_validation.json','scientific_gate_report.json','next_stage_decision.json','pilot_execution_report_zh.md','data_dictionary.json','source_provenance.json','manifest.json']:
        check('release_'+name,(OUT/'release'/name).exists())
    for item in json.loads((OUT/'release/manifest.json').read_text()):check('release_sha256:'+item['path'],sha256(OUT/'release'/item['path'])==item['sha256'])
    for ext in ['svg','pdf','png']:check('six_figures_'+ext,len(list((OUT/'figures').glob('Fig*.'+ext)))==6)
    physical=json.loads((OUT/'validation/physical_validation.json').read_text());decision=json.loads((OUT/'validation/next_stage_decision.json').read_text())
    check('physical_not_falsely_passed',physical['physical_validation_passed'] is False and decision['allow_full_production'] is False)
    result=dict(software_products_verified=all(c['passed'] for c in checks),physical_validation_passed=False,allow_full_production=False,checks=checks,check_count=len(checks),decision=decision['decision'])
    dump(OUT/'validation/software_and_scientific_verification.json',result)
    if not result['software_products_verified']:raise AssertionError([c for c in checks if not c['passed']])
    return result
