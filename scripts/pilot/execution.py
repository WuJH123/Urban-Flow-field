from .pipeline import *
from .experiments import leitao,reconstruct
from .validation import validate,sensitivities
from .washtreet import acquire_washtreet,process_washtreet,raw_geometry_audit
from .masks import annotate_masks
from .perspective import enforce_pixel_only
from .products import export,gates
from .figures import figures
from .verify_physical import verify_physical
from .remotezip import catalog
import requests,zipfile

STAGES=['freeze','align','geometry','timeline','velocity','perspective','masks','leitao','validate','sensitivity','reconstruct','washtreet','export','figures','gates','verify']
MARKERS={'perspective':['validation/perspective_policy.json'],'masks':['masks/mask_registry.json','validation/static_background_residuals.csv'],'freeze':['metadata/frozen_inputs.json'],'align':['references/reference_alignment.parquet','references/reference_deduplication.json'],'geometry':['calibration/geometry_validation.json'],'timeline':['validation/timing_validation.json','metadata/frame_time_mapping.parquet'],'velocity':['validation/pilot_metrics.csv'],'leitao':['validation/leitao_physical_report.json'],'validate':['validation/time_product_metrics.csv'],'sensitivity':['validation/parameter_sensitivity.csv'],'reconstruct':['reconstruction/sparse_metrics.csv'],'washtreet':['validation/washtreet_report.json'],'export':['release/manifest.json'],'figures':['figures/figure_contract.json'],'gates':['validation/scientific_gate_report.json'],'verify':['validation/software_and_scientific_verification.json']}

def ensure_washtreet_metadata():
    folder=OUT/'metadata';folder.mkdir(parents=True,exist_ok=True)
    p=folder/'washtreet_record.json'
    if not p.exists():dump(p,requests.get('https://zenodo.org/api/records/3239401',timeout=60).json())
    record=json.loads(p.read_text())
    for name in ['1_TestsDescription.pdf','Readme.pdf','5_VelocityResults.zip']:
        target=folder/name
        if not target.exists():
            r=requests.get('https://zenodo.org/records/3239401/files/'+name+'?download=1',timeout=90);r.raise_for_status();target.write_bytes(r.content)
        f=next(f for f in record['files'] if f['key']==name)
        if hashlib.md5(target.read_bytes()).hexdigest()!=f['checksum'].split(':')[1]:raise ValueError('WASHTREET metadata checksum')
    from pypdf import PdfReader
    for p in folder.glob('*.pdf'):
        p.with_suffix('.txt').write_text('\n'.join(page.extract_text() or '' for page in PdfReader(p).pages),encoding='utf8')
    with zipfile.ZipFile(folder/'5_VelocityResults.zip') as z:
        for name in z.namelist():
            if not (OUT/'references/washtreet'/name).resolve().is_relative_to((OUT/'references/washtreet').resolve()):raise ValueError('unsafe archive path')
        z.extractall(OUT/'references/washtreet')
    for name,target in [('4_ProcessedFrames_SteadyFlow.zip','washtreet_processed_zip_members.json'),('3_SpatialCalibration.zip','3_SpatialCalibration.zip.members.json'),('2.3_RawVideos_Particles_80mmh.zip','2.3_RawVideos_Particles_80mmh.zip.members.json')]:
        path=folder/target
        if not path.exists():
            f=next(f for f in record['files'] if f['key']==name);dump(path,catalog('https://zenodo.org/records/3239401/files/'+name+'?download=1',f['size']))

def washtreet(cfg):
    ensure_washtreet_metadata();acquire_washtreet(cfg);process_washtreet(cfg);raw_geometry_audit(cfg)

def run(cfg,args):
    if args.stage=="resume":args.resume=True
    if args.verify_only:
        result=verify_physical(cfg);print(json.dumps({k:v for k,v in result.items() if k!='checks'},ensure_ascii=False));return
    stages=STAGES if args.stage in ('all','resume') else [s.strip() for s in args.stage.split(',')]
    for stage in stages:
        if stage not in STAGES:raise ValueError('Unknown stage '+stage)
    cache=OUT/'metadata/stage_cache';cache.mkdir(parents=True,exist_ok=True)
    raw=list((ROOT/'data/raw').rglob('*'));raw=[p for p in raw if p.is_file()]
    code=list((ROOT/'scripts/pilot').glob('*.py'))+[ROOT/'run_pilot.py']
    key=content_key(raw+code,cfg)
    handlers={'freeze':freeze,'align':align_references,'geometry':calibrate,'timeline':audit_timeline,'velocity':lambda c:velocity_bodart(c,True),'perspective':enforce_pixel_only,'masks':annotate_masks,'leitao':leitao,'validate':validate,'sensitivity':sensitivities,'reconstruct':reconstruct,'washtreet':washtreet,'export':export,'figures':figures,'gates':gates,'verify':verify_physical}
    errors=[]
    for stage in stages:
        path=cache/(stage+'.json');markers=[OUT/p for p in MARKERS[stage]]
        if args.resume and stage not in ('freeze','export','gates','verify') and path.exists():
            old=json.loads(path.read_text())
            if old['key']==key and all(p.exists() for p in markers) and all(sha256(OUT/p)==h for p,h in old['markers'].items()):
                print('RESUME_STAGE',stage,flush=True);continue
        print('START_STAGE',stage,flush=True)
        try:
            handlers[stage](cfg)
            dump(path,dict(key=key,markers={p.relative_to(OUT).as_posix():sha256(p) for p in markers if p.exists()}))
            # Reports copied after gates must be included in the release manifest.
            if stage=='gates':export(cfg)
            print('DONE_STAGE',stage,flush=True)
        except Exception as error:
            import traceback
            traceback.print_exc();errors.append(dict(stage=stage,error=str(error)))
            print('FAILED_STAGE',stage,'continuing independent stages',flush=True)
    dump(OUT/'metadata/run_summary.json',dict(stages=stages,errors=errors,software_execution_complete=not errors,scientific_success='consult validation/scientific_gate_report.json'))
    if errors:raise SystemExit(1)
