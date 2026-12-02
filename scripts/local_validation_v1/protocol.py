from .common import *
import shutil, psutil, platform
def freeze():
    init();p=OUT/'config/validation_protocol.yaml';c=config()
    if p.exists():
        if yaml.safe_load(p.read_text(encoding='utf8'))['configuration']!=c:raise ValueError('Protocol amendment required')
        return
    spec=ROOT/'docs/local_validation_v1_specification_zh.md'
    if spec.exists():shutil.copy2(spec,OUT/'config/user_specification_zh.md')
    record=dict(version='1',utc=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),base_commit=git('rev-parse','HEAD'),configuration=c,
      physical_necessities=['source/license/checksum','reliable time/scale for metric variables','camera versus material distinction','reference support matching','missing not zero','no target leakage','independent numerical recomputation'],
      split={'motion':'M01/M03 development; M02/M04/M05/M06 frozen heldout trajectories, same kinematics not independent hydro','hydro':'S01 development; S02/S03 scenario evaluation, mesh sensitivity separate','real':'historical Liege/Bodart regression; new field acquisition is new source; manual unreviewed remains BLOCKED'},
      stop_conditions=['no sensor-fitted scale','unknown field geometry -> pixel only','no human -> blocked not fabricate','no raw experiment video -> hydro only','no external-account access -> record blocked','no full local production'],
      reference_semantics={'REAL_FIELD':'published visual reference B not dense instrument truth','SYNTHETIC_KINEMATIC':'known 3D rendering reference','NUMERICAL_HYDRO':'depth averaged','SYNTHETIC_HYDRO_RENDER':'surface=depth average explicit generative assumption','RECONSTRUCTED':'prediction not observation'},
      resource_budget_gb=c['storage_budget_gb'],hardware={'python':sys.version,'platform':platform.platform(),'cpu_threads':psutil.cpu_count(),'ram_bytes':psutil.virtual_memory().total,'free_disk_bytes':shutil.disk_usage(ROOT).free},
      historical_protocols_unchanged=True)
    p.write_text(yaml.safe_dump(record,allow_unicode=True,sort_keys=False),encoding='utf8')
    dump(OUT/'metadata/input_freeze.json',dict(config_sha256=sha(ROOT/'configs/local_validation_v1.yaml'),protocol_sha256=sha(p),git_head=record['base_commit'],git_status=git('status','--porcelain')))
def history_audit():
    # Read real reference arrays rather than quoting old report values.
    results=[]
    for p in sorted((ROOT/'pilot_v03/references').glob('bodart_fair_01_particles_*.npz')):
        if p.stem.endswith('_1s'):continue
        z=np.load(p);m=z['common_mask']&z['test'][:,None] if z['test'].ndim==1 else z['common_mask']
        if m.shape!=z['prediction'].shape[:-1]:raise ValueError('Reference support shape')
        good=m&np.isfinite(z['prediction']).all(-1)&np.isfinite(z['reference']).all(-1)
        results.append(dict(product=p.stem,n=int(good.sum()),epe=float(np.linalg.norm(z['prediction'][good]-z['reference'][good],axis=-1).mean()),sha256=sha(p)))
    p=ROOT/'pilot_v03/references/liege_v03_mean_comparison.npz';z=np.load(p);good=np.isfinite(z['prediction']).all(-1)&np.isfinite(z['reference']).all(-1);results.append(dict(product='Liege_filtered_mean',n=int(good.sum()),epe=float(np.linalg.norm(z['prediction'][good]-z['reference'][good],axis=-1).mean()),sha256=sha(p)))
    d=pd.read_csv(ROOT/'pilot_v03/references/manual_annotation_tasks/annotation_tasks.csv');human=int(d.annotation_status.isin(['HUMAN_REVIEWED','REPEAT_REVIEWED']).sum());dump(OUT/'reports/historical_input_audit.json',dict(actual_arrays=results,human_reviewed=human,old_results_not_rerun=True))
if __name__=='__main__':freeze();history_audit()
