"""Content-verified stage checkpoints; no timestamp-only completion tests."""
from .common import *

ARTIFACTS={
 'preflight':['metadata/environment.json','metadata/historical_sha256_manifest.json'],
 'acquire':['data_registry/new_raw_files.csv','data_registry/usgs_files.csv','data_registry/citation_verification.csv'],
 'audit':['data_processed/tweed_reference_pairs.parquet','tables/tweed_survey_metrics.csv','tables/fagour_profile_alpha.csv','tables/liege_instrument_summary.csv','tables/bfh_hydrograph_audit.csv'],
 'vision':['data_processed/vgc_visual_pairs.parquet','data_processed/tweed_I_pixel_motion.parquet','experiments/vision/*_arrays.npz','tables/vgc_visual_metrics.csv','validation/tweed_pixel_motion_audit.json'],
 'hydrodynamics':['experiments/hydrodynamics/city/transient/*.npz','experiments/hydrodynamics/city/motion/*/reference.npz','experiments/hydrodynamics/city/motion/*/image_estimates.npz','experiments/hydrodynamics/liege/*.npz','experiments/hydrodynamics/bfh/*.npz','data_processed/new_mobile_observations.parquet','tables/liege_selected_holdout_metrics.csv','tables/bfh_model_metrics.csv','tables/physical_numerical_sensitivity.csv'],
 'fusion':['experiments/fusion/*.npz','experiments/fusion/*.parquet','tables/fusion_metrics.csv','tables/conditional_physics_ablation.csv'],
 'mobile':['experiments/mobile_sensing/*.npz','experiments/mobile_sensing/*.parquet','tables/mobile_capacity_metrics.csv','tables/bodart_common_support_metrics.csv','data_processed/standardized_observations.parquet'],
 'figures':['figures/Figure_*.png','figures/Figure_*.pdf','figures/Figure_*.svg'],
 'manuscript':['reports/CEUS_v2_final_scientific_acceptance_zh.md','manuscript/CEUS_v2_manuscript_draft.md','manuscript/Table_*.csv']}

def fingerprint():
    # Any scientific implementation/config revision invalidates stage registration.
    files=list((OUT/'src').glob('*.py'))+[OUT/'configs/protocol.yaml']
    return hashlib.sha256(''.join(str(p.relative_to(OUT))+sha(p) for p in sorted(files)).encode()).hexdigest()

def record(stage):
    for pattern in ARTIFACTS[stage]:
        if not any(p.is_file() for p in OUT.glob(pattern)):raise ValueError('Missing expected stage artifact: '+pattern)
    files=sorted(set(p for pattern in ARTIFACTS[stage] for p in OUT.glob(pattern) if p.is_file()))
    if not files:raise ValueError('Empty stage artifacts')
    dump(OUT/f'metadata/checkpoints/{stage}.json',dict(fingerprint=fingerprint(),stage=stage,files=[dict(path=p.relative_to(OUT).as_posix(),bytes=p.stat().st_size,sha256=sha(p)) for p in files],source_identity='raw source checksum registries + preflight historical manifest',scope='numeric artifacts; acquisition separately validates raw-file repository checksums'))

def reusable(stage):
    p=OUT/f'metadata/checkpoints/{stage}.json'
    if not p.exists():return False
    j=json.loads(p.read_text(encoding='utf8'))
    if j['fingerprint']!=fingerprint():return False
    return all((OUT/r['path']).is_file() and (OUT/r['path']).stat().st_size==r['bytes'] and sha(OUT/r['path'])==r['sha256'] for r in j['files'])

def verify_browser_sources():
    p=OUT/'data_registry/tweed_browser_downloads.csv'
    if not p.exists():return
    d=pd.read_csv(p)
    for r in d.itertuples():
        f=DATA/'River_Tweed'/r.file_name
        if not f.exists() or sha(f)!=r.sha256:raise ValueError('Browser source hash changed or missing: '+r.file_name)
