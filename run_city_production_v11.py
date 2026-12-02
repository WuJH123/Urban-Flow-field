"""HydroFlow-Bench v1.1: bounded, evidence-scoped single-city production."""
import argparse,os,json,importlib,time,traceback,hashlib
from pathlib import Path

def main():
    p=argparse.ArgumentParser();p.add_argument('--config',default='configs/city_rive_de_gier_v11.yaml');p.add_argument('--stage',default='all');p.add_argument('--resume',action='store_true');p.add_argument('--offline',action='store_true');p.add_argument('--verify-only',action='store_true');p.add_argument('--inventory-only',action='store_true');p.add_argument('--adopt-verified-existing',action='store_true',help='Record explicitly adopted module invocations only after independent numeric verification');p.add_argument('--download-budget-gb',type=float,default=10);p.add_argument('--workers',type=int,default=3);p.add_argument('--explain-record');p.add_argument('--variable');p.add_argument('--group');p.add_argument('--index');p.add_argument('--root');a=p.parse_args();os.environ['HYDROFLOW_CITY_CONFIG']=str(Path(a.config).resolve());os.environ['HYDROFLOW_WORKERS']=str(a.workers)
    from scripts.city_production_v11.common import ROOT,OUT,init,sha,dump,git
    init()
    if a.explain_record:
        from scripts.city_production_v11.products import explain
        from scripts.city_production_v11.common import clean
        print(json.dumps(clean(explain(a.explain_record,a.variable,a.group,a.index,a.root)),ensure_ascii=False,indent=2));return
    if a.verify_only:
        from scripts.city_production_v11.verify_science import run
        r=run(a.root);print(json.dumps({k:v for k,v in r.items() if k!='actual_checks'},ensure_ascii=False,indent=2));raise SystemExit(0 if r['status']=='PASS' else 1)
    modules={'C00':'protocol','C01':'video','C02':'source_vectors','C03':'field','C04':'spatial','C05':'hydro','C06':'motion','C07':'reconstruction','C08':'validation','C09':'products','C10':'finalize'}
    outputs={'C00':['metadata/production_protocol.yaml'],'C01':['field/full_video_registry.csv','field/full_frame_index.parquet','cache'],'C02':['references/source_vector_lineage.parquet','references/source_verified_velocity.zarr'],'C03':['field/field_full_metric_velocity.zarr','field/field_full_observation_points.parquet'],'C04':['spatial/city_terrain.tif','spatial/city_context.gpkg','spatial/model_domain.json'],'C05':['transient/hydro_reference.zarr','validation/hydro_convergence_metrics.csv'],'C06':['motion/video_registry.parquet','motion/image_observations.parquet','motion/surface_velocity_reference.zarr'],'C07':['validation/reconstruction_metrics.csv','reconstruction'],'C08':['quality/risk_coverage_curves.csv','validation/field_technical_validation.csv'],'C09':['metadata/data_dictionary.yaml','metadata/product_level_certification.csv'],'C10':['reports/city_production_decision.json','validation/release_isolation_verification.json']}
    outputs['C01']+=['field/source_image_to_video_frame.parquet','field/source_crop_alignment_report.json','quality/video_quality_flags.parquet']
    outputs['C02']=['references']
    outputs['C03']+=['field/field_full_native_motion.zarr','field/field_full_time_resolved.zarr','quality/field_geometry_quality.zarr','quality/field_temporal_support.zarr']
    outputs['C04']=['spatial']
    outputs['C05']=['transient','validation/hydro_convergence_metrics.csv']
    outputs['C06']=['motion']
    outputs['C08']+=['quality']
    outputs['C09']+=['metadata/value_provenance_registry.json','metadata/source_licenses.yaml']
    outputs['C10']+=['figures']
    def fingerprint(stage):
        code=[(p.name,sha(p)) for p in sorted((ROOT/'scripts/city_production_v11').glob('*.py'))];inputs=[(p.name,sha(p)) for p in sorted((ROOT/'configs').glob('city*v11*'))];return hashlib.sha256(json.dumps([stage,code,inputs],sort_keys=True).encode()).hexdigest()
    def actual(stage):
        paths=[]
        for rel in outputs[stage]:
            p=OUT/rel
            if not p.exists():return None
            paths.extend(sorted(p.rglob('*')) if p.is_dir() else [p])
        return {p.relative_to(OUT).as_posix():sha(p) for p in paths if p.is_file()}
    if a.inventory_only:
        files=[p for p in OUT.rglob('*') if p.is_file()];print(json.dumps(dict(files=len(files),bytes=sum(p.stat().st_size for p in files),available_modules={s:all((OUT/r).exists() for r in o) for s,o in outputs.items()}),indent=2));return
    selected=list(modules) if a.stage=='all' else [a.stage.upper()]
    if any(s not in modules for s in selected):p.error('stage must be all or C00..C10')
    receipts=OUT/'metadata/stage_receipts';receipts.mkdir(exist_ok=True);failed=[]
    if a.adopt_verified_existing:
        from scripts.city_production_v11.verify_science import run as verify
        if verify()['status']!='PASS':raise SystemExit('Cannot adopt outputs failing independent numerical verification')
        for stage in selected:
            hashes=actual(stage)
            if not hashes:raise SystemExit('Missing actual products: '+stage)
            dump(receipts/(stage+'.json'),dict(stage=stage,fingerprint=fingerprint(stage),outputs=hashes,status='ADOPTED_EXISTING_NUMERICALLY_VERIFIED',elapsed_s=None,git_commit=git('rev-parse','HEAD'),independent_verification_sha256=sha(OUT/'validation/independent_numeric_verification.json'),note='Existing actual module invocations explicitly imported after independent array verification; elapsed runtime is not invented; see original logs and code snapshots'))
        print('ADOPTED_VERIFIED_MODULE_OUTPUTS',len(selected));return
    if a.resume and any(s in selected for s in ['C01','C02','C03']):
        from scripts.city_production_v11.bootstrap import run as acquire
        acquire(a.offline,a.download_budget_gb)
    for stage in selected:
        dependencies={'C00':[],'C01':['C00'],'C02':['C00'],'C03':['C01','C02'],'C04':['C00'],'C05':['C04'],'C06':['C05'],'C07':['C06'],'C08':['C03','C07'],'C09':['C08'],'C10':['C09']}
        if any(dep in failed for dep in dependencies[stage]) or 'C00' in failed:
            failed.append(stage);dump(OUT/'logs'/(stage+'_failure.json'),dict(status='BLOCKED',reason='required preceding stage failed',dependencies=dependencies[stage]));print(stage,'BLOCKED_DEPENDENCY',flush=True);continue
        receipt=receipts/(stage+'.json');previous=json.loads(receipt.read_text()) if receipt.exists() else None;now=actual(stage) if a.resume else None
        if previous and previous['fingerprint']==fingerprint(stage) and previous['outputs']==now:print(stage,'REUSED_VERIFIED_HASHES',flush=True);continue
        started=time.time()
        try:
            if stage in ['C01','C02']:
                from scripts.city_production_v11.bootstrap import run as acquire
                acquire(a.offline,a.download_budget_gb)
            module=importlib.import_module('scripts.city_production_v11.'+modules[stage])
            if stage=='C04':
                module.run(a.offline)
                from scripts.city_production_v11.context import run as context
                context(a.offline)
            elif stage=='C10':
                from scripts.city_production_v11.figures import run as figures
                from scripts.city_production_v11.verify_science import run as verify
                verify();figures();module.run()
            else:module.run()
            hashes=actual(stage)
            if not hashes:raise RuntimeError('Required actual outputs missing')
            dump(receipt,dict(stage=stage,fingerprint=fingerprint(stage),outputs=hashes,elapsed_s=time.time()-started,git_commit=git('rev-parse','HEAD'),status='EXECUTED',note='scientific status independently assigned per product, not inferred from this execution receipt'));print(stage,'EXECUTED',flush=True)
        except Exception as e:
            failed.append(stage);dump(OUT/'logs'/(stage+'_failure.json'),dict(error=repr(e),traceback=traceback.format_exc()));print(stage,'BLOCKED_OR_FAILED',repr(e),flush=True)
    if failed:raise SystemExit('Stages failed: '+','.join(failed))

if __name__=='__main__':main()
