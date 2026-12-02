from .common import *
import platform,shutil,importlib.metadata as metadata

def run():
    init();p=OUT/'metadata/production_protocol.yaml';c=config()
    if p.exists():
        if yaml.safe_load(p.read_text(encoding='utf8'))['configuration']!=c:raise ValueError('Create protocol amendment before changing frozen configuration')
        return
    record=dict(version='1.1-1',frozen_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),base_commit=git('rev-parse','HEAD'),configuration=c,scope=['all six original videos; all actual raw frame pairs','source vectors individually classified by coordinates and pair identity','real official city context; no false grid georeference','geography-constrained synthetic hydraulic boundaries, no event truth claim','independent C_H04 development and C_H05 hydraulic test','actual camera image estimates, asynchronous stage gaps, negative outcomes retained'],physical_necessities=['actual PTS and scale/mapping provenance for physical velocity','source units and grid/axis/time identity','no fake material reference, absolute time or EPSG position','no hidden target or future oracle pose as baseline input','independent release re-read'],source_reference_classes=['PUBLISHED_SOURCE_REFERENCE','HUMAN_REVIEWED_TRACK','NUMERICAL_REFERENCE','RENDERED_MOTION_REFERENCE'],uncertainty='unknown remains UNKNOWN; sensitivities not calibrated confidence intervals')
    p.write_text(yaml.safe_dump(record,allow_unicode=True,sort_keys=False),encoding='utf8')
    versions={}
    for k in ['numpy','scipy','pandas','av','opencv-python-headless','xarray','zarr','pyarrow','rasterio','geopandas','pyproj','shapely']:
        try:versions[k]=metadata.version(k)
        except metadata.PackageNotFoundError:versions[k]='NOT_INSTALLED_IN_THIS_INTERPRETER'
    dump(OUT/'metadata/environment_lock.json',dict(python=sys.version,executable=sys.executable,platform=platform.platform(),packages=versions,external_commands={k:shutil.which(k) for k in ['ffmpeg','ffprobe','nvidia-smi']},anuga_python=os.environ.get('HYDROFLOW_ANUGA_PYTHON',str(ROOT/'.venv-hydro-v1/Scripts/python.exe'))))
    dump(OUT/'metadata/storage_preflight.json',dict(disk_free_bytes=shutil.disk_usage(ROOT).free,budget_gb=c['storage_budget_gb'],not_a_scientific_gate=True))
    dump(OUT/'metadata/production_dependency_graph.json',{f'C{i:02}':([] if i==0 else ['C00'] if i in [1,2,4] else ['C01','C02'] if i==3 else ['C04'] if i==5 else ['C05'] if i==6 else ['C06'] if i==7 else ['C03','C07'] if i==8 else ['C01','C02','C03','C04','C05','C06','C07','C08'] if i==9 else ['C09']) for i in range(11)})
    frozen=[]
    for base in [ROOT/'local_validation_v1',ROOT/'docs/local_validation_v1_results']:
        for file in sorted(base.rglob('*')):
            if file.is_file():frozen.append(dict(path=file.relative_to(ROOT).as_posix(),bytes=file.stat().st_size,sha256=sha(file)))
    dump(OUT/'metadata/historical_preservation_manifest.json',dict(previous_19305_manifest_path='pilot_v03/audit/historical_files_frozen.json',previous_manifest_sha256=sha(ROOT/'pilot_v03/audit/historical_files_frozen.json') if (ROOT/'pilot_v03/audit/historical_files_frozen.json').exists() else 'NOT_APPLICABLE_FRESH_REPRODUCTION',v1_frozen_files=frozen,user_dynamic_annotation_file='local_validation_v1/fixed/annotation_workbench/human_reviews.jsonl; user may append independently'))
    table(OUT/'metadata/data_scope_registry.csv',[dict(module=x,role=y,physics_truth_link='none across real event and synthetic scenarios') for x,y in zip('ABCDEF',['field','official geographic context','references and quality','numerical scenarios','3D generated camera/material','asynchronous heldout reconstruction'])])
    print('PROTOCOL_FROZEN',len(frozen),'historical v1 files',flush=True)
if __name__=='__main__':run()
