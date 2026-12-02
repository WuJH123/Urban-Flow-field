"""Bounded HydroFlow local scientific validation; does not start full production."""
import argparse,os,time,traceback,importlib
from pathlib import Path

def artifact_signature(path):
    import hashlib
    from scripts.local_validation_v1.common import sha
    path=Path(path)
    if not path.exists():return None
    if path.is_file():return sha(path)
    files=sorted(p for p in path.rglob('*') if p.is_file())
    if not files:return None
    return hashlib.sha256(''.join(str(p.relative_to(path))+sha(p) for p in files).encode()).hexdigest()

def main():
    p=argparse.ArgumentParser();p.add_argument('--config',default='configs/local_validation_v1.yaml');p.add_argument('--stage',default='all',choices=['all']+[f'P{i:02}' for i in range(14)]);p.add_argument('--resume',action='store_true');p.add_argument('--offline',action='store_true');p.add_argument('--verify-only',action='store_true');p.add_argument('--inventory-only',action='store_true');p.add_argument('--storage-budget-gb',type=float,default=10);p.add_argument('--download-budget-gb',type=float);p.add_argument('--workers',type=int,default=3);a=p.parse_args()
    os.environ['HYDROFLOW_CONFIG']=str(Path(a.config).resolve());os.environ['HYDROFLOW_WORKERS']=str(max(1,a.workers))
    from scripts.local_validation_v1.common import OUT,ROOT,dump,sha,config,table,init
    init()
    if a.verify_only:
        from scripts.local_validation_v1.verify_science import run
        r=run(write=True);print('INDEPENDENT_INTEGRITY',r['computational_integrity'],'CHECKS',r['computational_checks']);return 0 if r['computational_integrity'] else 1
    from scripts.local_validation_v1 import protocol,sources,field,annotation,manual_validation,verify_manual,motion,pose_klt,controls2d,hydro,coupling,reconstruction,products,figures,finalize,source_inheritance
    def field_stage():field.run();source_inheritance.run()
    def manual():
        annotation.prepare();manual_validation.run();verify_manual.report_and_figure(verify_manual.verify())
    def cameras():motion.run();pose_klt.run();controls2d.run()
    stages={'P00':lambda:(protocol.freeze(),protocol.history_audit()),'P01':lambda:sources.acquire(a.offline,a.download_budget_gb or a.storage_budget_gb),'P02':field_stage,'P03':manual,'P04':cameras,'P05':hydro.run,'P06':coupling.run,'P07':reconstruction.run,'P08':lambda:products.external(a.offline),'P09':products.normalize,'P10':products.quality,'P11':lambda:(products.literature(a.offline),products.certify()),'P12':figures.run,'P13':finalize.run}
    if a.inventory_only:stages={'P01':stages['P01']}
    elif a.stage!='all':stages={a.stage:stages[a.stage]}
    signatures={'P00':['config/validation_protocol.yaml'],'P01':['metadata/source_file_inventory.parquet'],'P02':['field/field_event_registry.parquet'],'P03':['fixed/reviewed_tracks.parquet','fixed/trajectory_local_image_support.npz'],'P04':['motion/motion_baseline_metrics_klt.csv'],'P05':['transient/hydro_scenario_registry.csv'],'P06':['transient/coupled_sequence_registry.csv','transient/coupled_particle_tracks.parquet'],'P07':['reconstruction/reconstruction_metrics.csv'],'P08':['reports/MARV_external_validation_report.json'],'P09':['metadata/standardized_observations.parquet'],'P10':['quality/risk_coverage_curves.csv'],'P11':['reports/scientific_novelty_evidence.csv'],'P12':['figures/figure_contracts.json']}
    signatures['P02']+=['field/field_native_velocity.zarr','field/source_inherited_velocity.zarr']
    signatures['P03']+=['fixed/frozen_piv_support_subset.npz']
    signatures['P04']+=['motion/M01/reference.npz','motion/M08_TURN_HOLDOUT/reference.npz']
    signatures['P05']+=['transient/hydro_reference.zarr']
    signatures['P06']+=['transient/coupled_rk2']
    signatures['P07']+=['reconstruction/reconstruction_predictions.zarr']
    dependencies={'P02':['metadata/source_file_inventory.parquet'],'P03':['fixed/annotation_workbench/tasks.json','fixed/annotation_workbench/camera.json'],'P06':['transient/S02_dx0.4_dt0.2_dry1mm_boundaryfix.npz'],'P07':['transient/coupled_rk2','transient/S02_BACKGROUND_dx0.4_dt0.2_dry1mm_boundaryfix.npz'],'P09':['field/field_observation_points.parquet','fixed/reviewed_tracks.parquet','field/source_inherited_velocity.zarr'],'P10':['field/field_native_velocity.zarr','motion/motion_baseline_metrics_klt.csv'],'P11':['metadata/source_file_inventory.parquet','field/source_inheritance_metrics.csv'],'P12':['field/field_event_registry.parquet','motion/motion_baseline_metrics_klt.csv','reconstruction/causal_offline_comparison.csv','fixed/trajectory_piv_comparison.parquet']}
    import hashlib,json,shutil,psutil,threading
    codehash=hashlib.sha256(''.join(sha(f) for f in sorted((ROOT/'scripts/local_validation_v1').glob('*.py'))).encode()).hexdigest();peak={'rss_bytes':0,'output_bytes_sampled':0};stop=threading.Event();started=time.perf_counter()
    def monitor():
        proc=psutil.Process()
        while not stop.is_set():
            peak['rss_bytes']=max(peak['rss_bytes'],proc.memory_info().rss);peak['output_bytes_sampled']=max(peak['output_bytes_sampled'],sum(f.stat().st_size for f in OUT.rglob('*') if f.is_file()));stop.wait(5)
    thread=threading.Thread(target=monitor,daemon=True);thread.start();runtime=[]
    try:
        for name,fn in stages.items():
            begin=time.perf_counter();marker=OUT/'logs/stage_cache'/(name+'.json');evidence=[OUT/s for s in signatures.get(name,[])];key=hashlib.sha256((codehash+sha(Path(a.config))).encode()).hexdigest()
            key+=hashlib.sha256(''.join(str(s)+str(artifact_signature(OUT/s)) for s in dependencies.get(name,[])).encode()).hexdigest()
            if name=='P03' and (OUT/'fixed/annotation_workbench/human_reviews.jsonl').exists():key+=sha(OUT/'fixed/annotation_workbench/human_reviews.jsonl')
            if a.resume and name not in ['P01','P13'] and marker.exists():
                m=json.loads(marker.read_text(encoding='utf8'))
                if m['key']==key and all(artifact_signature(f) is not None and artifact_signature(f)==m['outputs'].get(str(f.relative_to(OUT))) for f in evidence):
                    print(name,'REUSED_VERIFIED_HASH',flush=True);runtime.append(dict(stage=name,status='REUSED',seconds=0));continue
            print(name,'RUNNING',flush=True)
            try:
                fn();dump(marker,dict(key=key,code_sha256=codehash,outputs={str(f.relative_to(OUT)):artifact_signature(f) for f in evidence if f.exists()}));runtime.append(dict(stage=name,status='EXECUTED',seconds=time.perf_counter()-begin));print(name,'EXECUTED',flush=True)
            except Exception as error:
                detail=traceback.format_exc();(OUT/'logs'/(name+'_failure.log')).write_text(detail,encoding='utf8');runtime.append(dict(stage=name,status='BLOCKED',reason=repr(error),seconds=time.perf_counter()-begin));print(name,'BLOCKED',repr(error),flush=True)
    finally:
        stop.set();thread.join(timeout=6);dump(OUT/'logs/latest_cli_run.json',dict(arguments=vars(a),code_sha256=codehash,elapsed_s=time.perf_counter()-started,stages=runtime,resource_measurement=peak,peak_scope='sampled only during this CLI invocation, not historical whole session',disk_free_bytes=shutil.disk_usage(ROOT).free));table(OUT/'logs/stage_runtime.csv',runtime)
    return 1 if any(r['status']=='BLOCKED' for r in runtime) else 0

if __name__=='__main__':raise SystemExit(main())
