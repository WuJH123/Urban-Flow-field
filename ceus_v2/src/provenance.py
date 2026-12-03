from .common import *
import importlib.metadata as md

def run():
    files=[]
    for root in [OUT/'src',OUT/'configs']:
        for p in sorted(root.glob('*')):
            if p.is_file():files.append(dict(path=p.relative_to(ROOT).as_posix(),bytes=p.stat().st_size,sha256=sha(p)))
    keyinputs=[V11/'spatial/model_domain.json',V11/'spatial/terrain_samples.npz',V11/'spatial/model_buildings.npz',V11/'transient/domain_geometry.json',V11/'transient/C_H04_dx3_dt1_cfl0.9.npz',V11/'transient/C_H04_BG_dx3_dt1_cfl0.9.npz',V11/'motion/image_observations.parquet']
    for p in keyinputs:files.append(dict(path=p.relative_to(ROOT).as_posix(),bytes=p.stat().st_size,sha256=sha(p)))
    for p in (DATA/'River_Tweed').glob('*'):
        if p.is_file():files.append(dict(path=str(p.relative_to(ROOT)),bytes=p.stat().st_size,sha256=sha(p)))
    dump(OUT/'metadata/run_provenance.json',dict(frozen_historical_commit='df26e186bf7e43d5eda494932d98697cfa4da176',current_commit=git('rev-parse','HEAD'),branch=git('branch','--show-current'),code_input_configuration_hashes=files,raw_repository_checksums='data_registry/new_raw_files.csv',historical_manifest_sha256=sha(OUT/'metadata/historical_sha256_manifest.json'),raw_sources='data_registry/source_evidence_registry.csv',scientific_scope='Primary image tests and post-primary oracle capacity controls explicitly separated'))
    requirements=[]
    for pkg in ['numpy','scipy','pandas','pyarrow','pyyaml','matplotlib','av','opencv-python-headless','h5py','shapely','xarray','zarr','requests','pymupdf']:
        try:requirements.append(pkg+'=='+md.version(pkg))
        except md.PackageNotFoundError:pass
    (OUT/'requirements-lock.txt').write_text('\n'.join(requirements)+'\n',encoding='utf8')
    stage=json.loads((OUT/'reports/stage_execution.json').read_text(encoding='utf8'));table(OUT/'reports/task_checklist.csv',[dict(task=r['stage'],execution_status=r['status'],scientific_note='G6 blocked: no achieved image gain; see separate scientific gates' if r['stage'] in ['fusion','mobile','manuscript'] else 'scope-limited actual evidence retained',seconds=r['seconds']) for r in stage])
if __name__=='__main__':run()
