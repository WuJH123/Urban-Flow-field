"""Resumable finite PSAT stages. Scientific failures do not impersonate software errors."""
from .common import *
import sys,traceback,contextlib,psutil
class Tee:
    def __init__(self,*streams):self.streams=streams
    def write(self,s):
        for f in self.streams:f.write(s);f.flush()
    def flush(self):
        for f in self.streams:f.flush()
def outputs(stage):
    mapping={'P00':['metadata/acceptance_protocol_v03.yaml','metadata/development_test_split.json','audit/historical_files_frozen.json','audit/freeze_receipt.json'],'P01':['audit/v02_independent_audit.json','audit/v02_issue_root_cause_matrix.csv','audit/v02_sparse_recalculation.csv','audit/v02_time_coverage.csv','references/v02'],'P02':['calibration/washtreet','calibration/washtreet_control_identity_audit.csv','calibration/washtreet_geometry_uncertainty.csv','calibration/washtreet_independent_distance_metrics.csv','calibration/washtreet_geometry_scope.json','validation/washtreet_final_calibration_report.json'],'P03':['metadata/frozen_velocity_config.yaml','validation/piv_development_configurations.csv'],'P04':['velocity_fields/washtreet_test1_regression','velocity_fields/washtreet_test1_upstream','velocity_fields/washtreet_test1_downstream','velocity_fields/washtreet_test4_regression','velocity_fields/washtreet_test4_upstream','velocity_fields/washtreet_test4_downstream','references/manual_annotation_tasks','references/real_tracer_validation.parquet','validation/manual_tracer_status.json'],'P05':['references/perks_Tiber_visual.npz','references/perks_Bradano_visual.npz','references/perks_Noce_visual.npz','references/perks_Tiber_operator.npz','references/perks_Bradano_operator.npz','references/perks_Noce_operator.npz','references/perks_reference_pairing.parquet','references/perks_sensor_observation_operator.json','sources/perks_source_registry.csv','validation/perks_tiber_validation.csv','validation/perks_bradano_validation.csv','validation/perks_noce_validation.csv','validation/independent_real_reference_report.json'],'P06':['validation/bodart_final_acceptance_report.json','validation/bodart_same_support_metrics.csv','references/bodart_original_simulation.npz']+[p.relative_to(OUT).as_posix() for p in (OUT/'references').glob('bodart_fair_*.npz')],'P07':['calibration/liege','validation/liege_final_validation_report.json','velocity_fields/liege_BU_P1_A1','references/liege_v03_mean_comparison.npz','validation/liege_mean_reference_comparison.csv'],'P08':['quality','uncertainty','validation/washtreet_v03_mean_reference_metrics.csv','validation/piv_reproduction_comparison.csv','validation/time_support_validation.csv','validation/qualified_time_windows.csv','validation/source_method_reproduction_report.json','validation/time_resolved_product_acceptance.json'],'P09':['reconstruction','benchmark'],'P10':['metadata/product_catalog.csv','metadata/data_dictionary.yaml','reports/production_whitelist.csv','reports/production_blacklist.csv','reports/formal_production_plan.yaml','validation/cross_facility_compatibility_report.json'],'P11':['literature/primary_evidence_registry.csv','reports/competitor_dataset_matrix_v03.csv','reports/scientific_novelty_evidence_v03.csv','reports/verified_data_increment_statistics.csv'],'P12':['figures'],'P13':['HydroFlow-Bench-v0.3-PSAT-candidate.zip','HydroFlow-Bench-v0.3-PSAT-candidate.zip.sha256','validation/release_reverification.json','reports/preproduction_acceptance.json','reports/scientific_gate_report_v03.json','reports/task_checklist_v03.csv']}
    found=[]
    for name in mapping[stage]:
        p=OUT/name
        if p.is_dir():found.extend(q for q in p.rglob('*') if q.is_file() and '__pycache__' not in q.parts)
        elif p.is_file():found.append(p)
    return sorted(set(found))
def fingerprint(stage):
    # Frozen original inputs, references, config and all code are explicit dependencies.
    inputs=[ROOT/'configs/pilot_v03.yaml',OUT/'audit/freeze_receipt.json',OLD/'sources/washtreet/frame_inventory.parquet',OUT/'metadata/acceptance_protocol_v03.yaml']
    inputs+=sorted((ROOT/'scripts/pilot_v03').glob('*.py'))
    inputs+=sorted((OUT/'metadata').glob('acceptance_protocol_v03_v*.yaml'))
    inputs+=sorted((OUT/'sources/perks').glob('file_inventory.csv'))
    inputs+=sorted((ROOT/'scripts/pilot_v02').glob('*.py'))
    if stage not in ['P00','P01','P02','P03']:inputs += [OUT/'metadata/frozen_velocity_config.yaml']
    inputs += [p for p in (OUT/'sources/perks').glob('article.json')]
    data=[(p.relative_to(ROOT).as_posix(),sha(p)) for p in inputs if p.exists()]
    dag={'P00':[],'P01':['P00'],'P02':['P00'],'P03':['P00','P02'],'P05':['P00'],'P06':['P00','P01'],'P07':['P00','P02'],'P04':['P03'],'P08':['P04','P05','P06','P07'],'P09':['P08'],'P10':['P08','P09'],'P11':['P10'],'P12':['P11'],'P13':['P12']}
    cachefile=OUT/'metadata/stage_cache.json';cache=json.loads(cachefile.read_text()) if cachefile.exists() else {}
    for dep in dag[stage]:
        snapshot=cache.get(dep)
        data.append(('dependency_'+dep,hashlib.sha256(json.dumps(snapshot,sort_keys=True).encode()).hexdigest()))
    return hashlib.sha256(json.dumps(data,sort_keys=True).encode()).hexdigest()
def run(args):
    init();specified=(ROOT/args.config).resolve();active=yaml.safe_load(specified.read_text(encoding='utf8'))
    if active!=cfg():raise ValueError('Only the frozen config is accepted; create explicit protocol amendment for changes')
    if args.workers<1 or args.workers>6:raise ValueError('workers must be1..6')
    if args.verify_only:
        if not args.original_only and (OUT/'HydroFlow-Bench-v0.3-revised-candidate.zip').exists():
            from .revised_release import independent
            result=independent(OUT/'HydroFlow-Bench-v0.3-revised-candidate.zip');print('LATEST_REVISED_DECISION',result['decision']);return
        from .release import isolated_verify
        result=isolated_verify();print('SCIENTIFIC_DECISION',result['scientific_status'],'PRODUCTION_AUTHORIZED',result['production_authorized']);return
    if args.offline:
        import requests
        def forbidden(*a,**k):raise RuntimeError('Offline mode forbids network requests')
        requests.sessions.Session.request=forbidden
    if args.revised_only:
        from .revised_orchestrator import run as revised_run
        revised_run(args);return
    cachefile=OUT/'metadata/stage_cache.json';cache=json.loads(cachefile.read_text()) if cachefile.exists() else {};execution=[]
    order=['P00','P01','P02','P03','P05','P06','P07','P04','P08','P09','P10','P11','P12','P13'] if args.stage=='all' else [args.stage]
    log=OUT/'logs'/('cli_'+time.strftime('%Y%m%d_%H%M%S')+'.log')
    with log.open('w',encoding='utf8') as stream,contextlib.redirect_stdout(Tee(sys.stdout,stream)),contextlib.redirect_stderr(Tee(sys.stderr,stream)):
        for stage in order:
            sig=fingerprint(stage);prior=cache.get(stage)
            if args.resume and prior and prior.get('signature')==sig and prior.get('engineering_status')=='COMPLETE':
                matches=all((OUT/r['path']).exists() and (OUT/r['path']).stat().st_size==r['bytes'] and sha(OUT/r['path'])==r['sha256'] for r in prior['outputs'])
                if not matches:raise RuntimeError(stage+' cached output integrity mismatch; repair or isolate failed output before resume')
                print(stage,'CACHED_VERIFIED',flush=True);execution.append(dict(stage=stage,status='CACHED_VERIFIED'));continue
            started=time.perf_counter();print(stage,'START',flush=True)
            try:
                if stage=='P00':
                    from .freeze import run as f;f()
                elif stage=='P01':
                    from .audit import run as f;f()
                elif stage=='P02':
                    from .geometry import run_washtreet;run_washtreet()
                elif stage=='P03':
                    from .production import develop;develop()
                elif stage=='P04':
                    from .production import run as f;f(args.workers)
                    from .aggregation_repair import run as f;f()
                    from .annotation import run as f;f()
                elif stage=='P05':
                    from .perks import acquire;acquire(args.offline,args.download_budget_gb)
                    from .perks_validation import run as f;f()
                elif stage=='P06':
                    from .bodart import run as f;f()
                elif stage=='P07':
                    from .geometry import run_liege_geometry;run_liege_geometry()
                    from .liege import run as f;f()
                    from .liege_comparison import run as f;f()
                elif stage=='P08':
                    from .evaluation import run as f;f()
                    from .interval_diagnostics import run as f;f()
                    from .temporal_statistics import run as f;f()
                elif stage=='P09':
                    from .sparse import run as f;f()
                elif stage=='P10':
                    from .catalog import run as f;f()
                elif stage=='P11':
                    from .literature import run as f;f(args.offline)
                elif stage=='P12':
                    from .figures import run as f;f()
                elif stage=='P13':
                    from .reports import generate;generate()
                    from .release import run as f;f()
                inventory=[dict(path=p.relative_to(OUT).as_posix(),bytes=p.stat().st_size,sha256=sha(p)) for p in outputs(stage)]
                cache[stage]=dict(signature=fingerprint(stage),engineering_status='COMPLETE',outputs=inventory,elapsed_s=time.perf_counter()-started);dump(cachefile,cache);execution.append(dict(stage=stage,status='EXECUTED',seconds=time.perf_counter()-started,outputs=len(inventory)));print(stage,'COMPLETE_ENGINEERING_NOT_SCIENTIFIC_PASS',flush=True)
            except Exception as e:
                cache[stage]=dict(signature=sig,engineering_status='FAILED',exception=repr(e));dump(cachefile,cache);dump(OUT/'metadata/cli_execution.json',dict(stages=execution,failed_stage=stage,error=repr(e)));traceback.print_exc();raise
        dump(OUT/'metadata/cli_execution.json',dict(stages=execution,offline=args.offline,workers=args.workers,production_started=False));print('RUN_COMPLETE; scientific statuses remain in reports/scientific_gate_report_v03.json',flush=True)
    if args.stage=='all' and not args.original_only:
        from .revised_orchestrator import run as revised_run
        revised_run(args)
