from .common import *
import shutil,platform,importlib.metadata as md

def run():
    init();p=OUT/'configs/protocol.yaml'
    if not p.exists():
        c=dict(version='CEUS-v2-1',frozen_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),historical_base='df26e186bf7e43d5eda494932d98697cfa4da176',branch=git('branch','--show-current'),seed=20261203,workers=3,download_budget_gb=10,source_priority=['TWEED','VGC2020_USGS_SAME_VIDEO_GROUP','LIEGE','BFHGO3','FAGOUR','BODART','RIVE'],splits=dict(synthetic_development=['C_H02','C_H04'],synthetic_exposed_regression=['C_H05'],synthetic_new_test=['CEUS_H06','CEUS_H07'],real='group by survey/layout/hydraulic history; prior published test results are exposed regression, not blind'),modes=['ORACLE','MAP_ASSISTED','OPERATIONAL_PROXY'],physics=dict(surface_depth_relation='estimate only from eligible co-located vertical profiles; otherwise keep variables separate',reference_wet_mask='evaluation and Oracle only; map/background geometry for operational',physical_penalty='only when depth, boundary and support are identifiable'),fusion=dict(graph_neighbors=6,temporal_lengths_s=[2,10,30],spatial_lengths_m=[3,8,15],graph_regularization=[.01,.1,1.],candidate_selection='development only, grouped holdout; no test-target mask, speed or future pose in Operational inputs',observation_covariance='development residual/quality model plus acquisition-level shared terms',sparse_time_step_s=2,max_nodes=160),ablation_labels=['BACKGROUND','NO_RELIABILITY','NO_TIME_SUPPORT','NO_TOPOLOGY','NO_PHYSICS','SPATIAL_INTERPOLATION','COVERAGE_REVISIT','BACKGROUND_ERROR','MODE','SURFACE_DEPTH'],statistics='independent survey/layout/hydraulic history units; no pixel bootstrap or claimed significance from two events',forbidden=['positive-gain-driven test filtering','source/algorithm duplicates counted independent','new artificial human annotation','surface=depth-average as a real observation relation'])
        p.write_text(yaml.safe_dump(c,allow_unicode=True,sort_keys=False),encoding='utf8')
    versions={}
    for name in ['numpy','scipy','pandas','av','opencv-python-headless','xarray','zarr','rasterio','geopandas','pyproj','shapely']:
        try:versions[name]=md.version(name)
        except md.PackageNotFoundError:versions[name]='MISSING'
    dump(OUT/'metadata/environment.json',dict(python=platform.python_version(),packages=versions,data_root=str(DATA),free_bytes=shutil.disk_usage(DATA).free,head=git('rev-parse','HEAD')))
    target=OUT/'metadata/historical_sha256_manifest.json'
    if target.exists():return
    rows=[]
    for directory in ['pilot_v01','pilot_v02','pilot_v03','local_validation_v1','city_production_v11','docs/city_production_v11_results']:
        for f in sorted((ROOT/directory).rglob('*')):
            if f.is_file():rows.append(dict(path=f.relative_to(ROOT).as_posix(),bytes=f.stat().st_size,sha256=sha(f)))
        print('HISTORY_FROZEN',directory,len(rows),flush=True)
    dump(target,rows);dump(OUT/'validation/history_preflight.json',dict(files=len(rows),bytes=sum(r['bytes'] for r in rows),all_actual_sha256=True))
if __name__=='__main__':run()
