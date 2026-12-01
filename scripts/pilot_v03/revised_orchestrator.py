"""Run only changed scientific evaluations; cache final published bytes and all inputs."""
from .revised_common import *
def signature():
    files=sorted((ROOT/'scripts/pilot_v03').glob('*.py'))+[ROOT/'configs/acceptance_protocol_v03_revised.yaml',OUT/'metadata/stage_cache.json',ROOT/'run_pilot_v03.py'];return hashlib.sha256(json.dumps([(str(p.relative_to(ROOT)),sha(p)) for p in files if p.exists()],sort_keys=True).encode()).hexdigest()
def run(args):
    init_revised();cachefile=REV/'metadata/pipeline_cache.json';key=signature();old=json.loads(cachefile.read_text()) if cachefile.exists() else {}
    if args.resume and old.get('signature')==key and old.get('engineering_status')=='PASS':
        if not all((OUT/r['path']).exists() and (OUT/r['path']).stat().st_size==r['bytes'] and sha(OUT/r['path'])==r['sha256'] for r in old['files']):raise ValueError('Revised published output hash mismatch')
        print('REVISED_PIPELINE_CACHED_VERIFIED',old['decision'],flush=True);return
    from .revised_geometry import run as geometry
    from .revised_temporal import run as temporal
    from .revised_metrics import run as metrics
    from .revised_sparse import run as sparse
    from .revised_acceptance import generate as certify
    from .verify_revised import verify
    from .revised_reports import generate
    from .revised_figures import run as figures
    from .revised_release import run as release
    for stage,function in [('R00_GEOMETRY',geometry),('R01_TEMPORAL',temporal),('R02_ERROR_DISTRIBUTIONS',metrics),('R03_CHANGED_SPARSE',sparse),('R04_PRODUCT_SCOPE',certify)]:print(stage,'START',flush=True);function();print(stage,'COMPUTED',flush=True)
    result=verify(OUT)
    dump(REV/'validation/independent_local_verification.json',result)
    if result['engineering_status']!='PASS':raise RuntimeError('Revised numeric checks failed: '+str(result['failures'][:30]))
    generate(result);figures();result,subset=release();files=[]
    for p in sorted(REV.rglob('*')):
        if p.is_file() and p!=cachefile and 'logs' not in p.parts:files.append(dict(path=p.relative_to(OUT).as_posix(),bytes=p.stat().st_size,sha256=sha(p)))
    for p in [OUT/'HydroFlow-Bench-v0.3-revised-candidate.zip',OUT/'HydroFlow-Bench-v0.3-qualified-subset.zip']:files.append(dict(path=p.relative_to(OUT).as_posix(),bytes=p.stat().st_size,sha256=sha(p)))
    dump(cachefile,dict(signature=signature(),engineering_status='PASS',decision=result['decision'],files=files,full_production_started=False));print('REVISED_COMPLETE',result['decision'],'PRODUCTION_AUTHORIZED',result['production_authorized'],'SCOPE_V0_V1_R_Q_ONLY',flush=True)
