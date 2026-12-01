"""Reproducible stage CLI with content-hashed inputs/outputs and offline enforcement."""
from .common import *
import argparse,threading,traceback,psutil,shutil

SCOPES={
 'P00':['metadata/baseline_freeze.json','metadata/v01_frozen_files.json','metadata/environment-lock.txt'],
 'P01':['audit/v01_reproduction_report.json','audit/v01_recomputed_metrics.csv','audit/v01_inventory_scope.csv'],
 'P02':['velocity_fields/01_particles_expanded','velocity_fields/01_mesh_expanded','velocity_fields/02_cloudy_pixel_only','velocity_fields/02_sunny_pixel_only','references/bodart_source_baseline','references/perspective_source_height_prior','validation/perspective_source_height_sensitivity.csv','validation/perspective_height_evidence_update.json','validation/bodart_source_parameter_baseline.csv','calibration/bodart_source_cameras.json'],
 'P03':['calibration/washtreet'],
 'P04':['sources/washtreet/frame_inventory.parquet','velocity_fields/washtreet_test1_regression','velocity_fields/washtreet_test1_upstream','velocity_fields/washtreet_test1_downstream','velocity_fields/washtreet_test4_regression','velocity_fields/washtreet_test4_upstream','velocity_fields/washtreet_test4_downstream','validation/washtreet_author_mean_comparison.csv'],
 'P05':['references/instrument_pairing_inventory.csv','references/usgs_file_inventory.csv','validation/instrument_reference_status.json','validation/usgs_minimal_pilot.json'],
 'P06':['uncertainty'], 'P07':['validation/cross_facility_validation_report.json','velocity_fields/liege_BU_P1_A1','references/liege'],
 'P08':['reconstruction'], 'P09':['metadata/product_catalog.csv','metadata/data_dictionary.json','metadata/source_licenses.json','masks/observability_masks.zarr'],
 'P10':['benchmark'], 'P11':['figures'], 'P12':['validation/scientific_gate_report.json','validation/independent_local_recalculation.json','reports/pilot_v02_execution_report_zh.md']}
MODULES={'P00':['audit_v01','external','inspect_sources'],'P01':['audit_v01'],'P02':['production','bodart_baseline','perspective_height_prior','numerics'],'P03':['geometry','cam1_controls','radial_diagnostic','sources'],'P04':['production','sources','numerics'],'P05':['external','usgs','usgs_pilot','sources','production'],'P06':['quality','diagnostics','numerics','production'],'P07':['liege','xlsx_read','production','sources'],'P08':['sparse','numerics'],'P09':['schema'],'P10':['benchmark'],'P11':['figures'],'P12':['release','verify_science','reports']}
DEPS={'P00':[],'P01':['P00'],'P02':['P01'],'P03':['P00'],'P04':['P00'],'P05':['P00'],'P06':['P02','P04'],'P07':['P00'],'P08':['P02','P04'],'P09':['P02','P04','P07'],'P10':['P08','P09'],'P11':['P03','P06','P08','P10'],'P12':['P01','P05','P09','P10','P11']}
DEPS['P09'].append('P06')
MODULES['P02'].append('bodart_evaluation_levels')
MODULES['P06'].append('observability')
MODULES['P06'].append('temporal_validation')
MODULES['P09'].append('observability')
SCOPES['P02'].append('validation/bodart_raw_filtered_time_mean_metrics.csv')
SCOPES['P12']+=['HydroFlow-Bench-v0.2-candidate.zip','HydroFlow-Bench-v0.2-candidate.zip.sha256','validation/release_reverification.json']
HASH_MEMO={}

def cache_ready(record,fingerprint,outputs,resume):
 return bool(resume and record and record.get('execution',{}).get('status')=='EXECUTED' and not record.get('execution',{}).get('memory_limit_exceeded',False) and record.get('key')==fingerprint and outputs and outputs==record.get('outputs'))

def input_files(stage):
 files=[]
 if stage=='P00':files=sorted(p for p in (ROOT/'data/raw').rglob('*') if p.is_file())
 if stage=='P01':files=[V01/'HydroFlow-Bench-v0.1-candidate.zip',V01/'references/bodart_unique.npz']
 if stage=='P02':files=[ARTICLE/(n+'.mp4') for n in ['01_particles','01_mesh','02_cloudy','02_sunny']]+[ARTICLE/'01z_ref_blender.dat',ARTICLE/'02z_ref_blender.dat',V01/'references/bodart_unique.npz']
 if stage=='P03':files=sorted((OUT/'sources/washtreet/raw').glob('*.tif'))+sorted((OUT/'sources/washtreet/raw').glob('*.MP4'))
 if stage=='P04':
  inv=OUT/'sources/washtreet/frame_inventory.parquet'
  if inv.exists():files=[inv]+[ROOT/p for p in pd.read_parquet(inv).path]
 if stage=='P05':files=sorted((OUT/'sources/usgs').rglob('*.csv'))+[OUT/'sources/usgs/ACS.MP4']
 if stage=='P07':
  base=OUT/'sources/liege/LSPIV_VideoData_BU/LSPIV_VideoData_BU/P1';files=sorted(base.rglob('*.xlsx'))+sorted(base.glob('*.dat'))+sorted(base.glob('*.MOV'))
 result=[]
 for p in files:
  if not p.is_file():result.append(dict(path=str(p.relative_to(ROOT)),missing=True));continue
  s=p.stat();k=(str(p),s.st_size,s.st_mtime_ns)
  if k not in HASH_MEMO:HASH_MEMO[k]=sha(p)
  result.append(dict(path=p.relative_to(ROOT).as_posix(),bytes=s.st_size,sha256=HASH_MEMO[k]))
 dump(OUT/'metadata'/('input_bindings_'+stage+'.json'),result);return result

def inventory(scopes):
 result=[]
 for scope in scopes:
  p=OUT/scope;files=sorted(p.rglob('*')) if p.is_dir() else [p]
  for f in files:
   if f.is_file():result.append(dict(path=f.relative_to(OUT).as_posix(),bytes=f.stat().st_size,sha256=sha(f)))
 return result

def key(stage,cfg,states):
 code=[Path(__file__),Path(__file__).with_name('common.py')]+[Path(__file__).with_name(n+'.py') for n in MODULES[stage]]
 extra=[ROOT/'scripts/pilot/core.py',ROOT/'scripts/pilot/pipeline.py'] if stage in ['P02','P04','P07'] else []
 if stage=='P02':extra += [ARTICLE/'01z_ref_blender.dat',ARTICLE/'02z_ref_blender.dat',V01/'references/bodart_unique.npz']
 if stage=='P12':extra+=list(Path(__file__).parent.glob('*.py'))+[ROOT/'run_pilot_v02.py']
 blob={'cfg':cfg,'code':[(str(p.relative_to(ROOT)),sha(p)) for p in code+extra],'raw_inputs':input_files(stage),'dependencies':{d:states.get(d,{}).get('outputs',[]) for d in DEPS[stage]}}
 return hashlib.sha256(json.dumps(blob,sort_keys=True).encode()).hexdigest()

def producer_key(stage,cfg):
 """Scientific producer binding independent of CLI-only cache/resource changes."""
 code=[Path(__file__).with_name(n+'.py') for n in MODULES[stage]]+[ROOT/'scripts/pilot/core.py',ROOT/'scripts/pilot/pipeline.py']
 return signature(cfg,code)

def preservation():
 frozen=json.loads((OUT/'metadata/v01_frozen_files.json').read_text(encoding='utf8'));failed=[]
 for row in frozen:
  p=ROOT/row['path']
  if not p.exists() or p.stat().st_size!=row['bytes'] or sha(p)!=row['sha256']:failed.append(row['path'])
 report=dict(status='PASS' if not failed else 'FAIL',checked_files=len(frozen),changed_or_missing=failed,historical_v01_not_rewritten=not failed);dump(OUT/'audit/v01_preservation_check.json',report)
 if failed:raise RuntimeError('Historical v0.1 preservation check failed')

def perform(stage,cfg,offline=False,resume_producer=True):
 if stage=='P00':
  from .audit_v01 import freeze
  from .external import evidence
  freeze(cfg);evidence(cfg,offline)
  if not offline:
   from .inspect_sources import main as inspect
   inspect()
 elif stage=='P01':
  from .audit_v01 import audit
  audit(cfg)
 elif stage=='P02':
  from .production import bodart,perspective
  from .bodart_baseline import run
  bodart(cfg,resume_producer);perspective(cfg,resume_producer);run(cfg,resume_producer)
  from .perspective_height_prior import run as height_prior
  height_prior()
  from .bodart_evaluation_levels import run as evaluate_levels
  evaluate_levels()
  from scripts.pilot.pipeline import camera
  cameras={}
  for case in ['01_particles','02_cloudy']:
   matrix,width,height,path=camera(case);cameras[case[:2]]=dict(matrix=matrix,width=width,height=height,source_sha256=sha(path),source=path.relative_to(ROOT).as_posix())
  dump(OUT/'calibration/bodart_source_cameras.json',cameras)
 elif stage=='P03':
  from .sources import acquire_large_member,Budget
  budget=Budget(cfg['resources']['download_budget_gb'],offline)
  for archive,contains in [('3_SpatialCalibration.zip','3.4_NoParticles_30mmh_Cam1.tif'),(cfg['washtreet']['raw_archive'],cfg['washtreet']['raw_member_contains'])]:acquire_large_member(cfg,budget,archive,contains)
  from .geometry import run
  from .cam1_controls import run as controls
  from .radial_diagnostic import run as radial
  run(cfg);controls();radial()
 elif stage=='P04':
  from .sources import acquire_frames,Budget
  from .production import washtreet,compare_washtreet
  acquire_frames(cfg,Budget(cfg['resources']['download_budget_gb'],offline));washtreet(cfg,resume_producer);compare_washtreet(cfg)
 elif stage=='P05':
  from .external import reference_inventory
  from .usgs import metadata
  from .usgs_pilot import run
  reference_inventory()
  if not (OUT/'references/usgs_file_inventory.csv').exists():metadata()
  run(cfg,offline)
 elif stage=='P06':
  from .quality import run
  from .diagnostics import multigap
  run(cfg);multigap(cfg)
  from .observability import run as image_proxies,other_sources
  image_proxies(cfg);other_sources(resume_producer)
  from .temporal_validation import run as temporal_support
  temporal_support(cfg)
  dump(OUT/'uncertainty/uncertainty_audit.json',dict(geometric_error='holdout residuals, not a calibrated covariance',time_error='source PTS/nominal TIFF cadence; no exposure clock uncertainty supplied',displacement_error='held-out synthetic error with conditional time alignment',water_elevation_error='perspective plane sensitivity only; Liege Z=.1 source report',instrument_reference_error='not independently paired',correlations_known=False,calibrated_95percent_CI=False,real_domain_transfer_status='BLOCKED_INDEPENDENT_REFERENCE',leitao_quality_transfer='pixel motion without independent metric geometry cannot establish physical risk transfer'))
  dump(OUT/'uncertainty/quality_feature_dictionary.json',dict(match_snr='PIV peak2peak ratio; not probability',forward_backward_px='advected backward-flow endpoint residual',texture_std='local image intensity standard deviation',normalized_median='3x3 vector residual normalized with .15px stabilizer',algorithm_disagreement_px='reference-free disagreement, not physical truth',support_fraction='finite duration/actual clipped window length',confidence='not calibrated; no95%confidence interval'))
 elif stage=='P07':
  from .sources import Budget
  record=json.loads((OUT/'sources/liege_record.json').read_text(encoding='utf8'));f=next(f for f in record['files'] if f['key']=='LSPIV_VideoData_BU.rar');Budget(cfg['resources']['download_budget_gb'],offline).file(f['links']['self'],OUT/'sources/liege'/f['key'],f['size'],f['checksum'])
  target=OUT/'sources/liege/LSPIV_VideoData_BU';done=target/'extraction_complete.json'
  if not done.exists():
   target.mkdir(exist_ok=True);r=subprocess.run(['tar','-xf',str(OUT/'sources/liege'/f['key']),'-C',str(target)],capture_output=True,text=True);dump(done,dict(returncode=r.returncode,stderr=r.stderr));assert r.returncode==0
  from .liege import run
  run(cfg,resume_producer)
 elif stage=='P08':
  from .sparse import run
  run(cfg,False)
 elif stage=='P09':
  from .schema import run
  run(cfg)
  from .observability import augment_masks
  augment_masks(cfg);shutil.copyfile(ROOT/'LICENSE-v0.2.txt',OUT/'release/CODE_LICENSE.txt')
 elif stage=='P10':
  from .benchmark import run
  run(cfg)
 elif stage=='P11':
  from .figures import run
  run(cfg)
 elif stage=='P12':
  from .verify_science import verify
  from .reports import generate
  from .release import pack,verify_package
  from .legacy_inputs import export
  export()
  receipt=OUT/'validation/release_reverification.json';previous_verified=receipt.exists() and json.loads(receipt.read_text(encoding='utf8')).get('engineering_status')=='PASS'
  preservation();r=verify(OUT,False);dump(OUT/'validation/independent_local_recalculation.json',r)
  if r['engineering_status']!='PASS':raise RuntimeError('Independent local recalculation failed: '+str(r['failures'][:5]))
  generate(cfg);pack();verify_package()
  if not previous_verified:generate(cfg);pack();verify_package()

def main():
 parser=argparse.ArgumentParser();parser.add_argument('--config',default='configs/pilot_v02.yaml');parser.add_argument('--stage',default='all',choices=['all']+list(SCOPES));parser.add_argument('--download-budget-gb',type=float);parser.add_argument('--resume',action='store_true');parser.add_argument('--offline',action='store_true');parser.add_argument('--verify-only',action='store_true');args=parser.parse_args();cfg=yaml.safe_load(Path(args.config).read_text(encoding='utf8'));init_dirs()
 if args.download_budget_gb is not None:cfg['resources']['download_budget_gb']=int(args.download_budget_gb) if args.download_budget_gb.is_integer() else args.download_budget_gb
 if args.offline:
  import requests
  def no_network(*a,**k):raise RuntimeError('Offline mode forbids HTTP requests')
  requests.sessions.Session.request=no_network
 if args.verify_only:
  from .release import verify_package
  preservation();verify_package();return
 statefile=OUT/'metadata/stage_cache.json';states=json.loads(statefile.read_text(encoding='utf8')) if statefile.exists() else {};stages=list(SCOPES) if args.stage=='all' else [args.stage];execution=[]
 for stage in stages:
  fingerprint=key(stage,cfg,states);cached=states.get(stage);outputs=inventory(SCOPES[stage]);skip=cache_ready(cached,fingerprint,outputs,args.resume)
  if skip:print('CACHED_VERIFIED',stage,flush=True);execution.append(dict(stage=stage,status='CACHED_OUTPUT_HASH_VERIFIED'));continue
  print('STAGE_START',stage,flush=True);start=time.perf_counter();process=psutil.Process();cpu0=sum(process.cpu_times()[:2]);samples=[];stop=threading.Event()
  def sample():
   while not stop.wait(.5):
    try:samples.append(process.memory_info().rss+sum(c.memory_info().rss for c in process.children(recursive=True) if c.is_running()))
    except psutil.Error:pass
  thread=threading.Thread(target=sample,daemon=True);thread.start();status='EXECUTED';error=None
  binding=producer_key(stage,cfg);resume_producer=not cached or ((not cached.get('producer_key') or cached['producer_key']==binding) and cached.get('execution',{}).get('status')=='EXECUTED' and outputs==cached.get('outputs'))
  try:perform(stage,cfg,args.offline,resume_producer)
  except Exception as e:status='FAIL';error=str(e);traceback.print_exc()
  finally:stop.set();thread.join();elapsed=time.perf_counter()-start
  peak=max(samples+[process.memory_info().rss]);record=dict(stage=stage,status=status,elapsed_s=elapsed,cpu_s=sum(process.cpu_times()[:2])-cpu0,peak_sampled_RSS_bytes=peak,memory_limit_bytes=int(cfg['resources']['memory_limit_gb']*1e9),memory_limit_exceeded=peak>cfg['resources']['memory_limit_gb']*1e9,error=error);execution.append(record);states[stage]=dict(key=fingerprint,producer_key=binding,outputs=inventory(SCOPES[stage]),execution=record);dump(statefile,states);print('STAGE_END',stage,status,f'{elapsed:.1f}s',flush=True)
 # Canonical metadata updates by P09 are reflected in the final content-addressed cache.
 if args.stage=='all':
  for stage in stages:states[stage]['outputs']=inventory(SCOPES[stage])
  for stage in stages:states[stage]['key']=key(stage,cfg,states)
  dump(statefile,states)
 dump(OUT/'metadata'/('offline_execution.json' if args.offline else 'cli_execution.json'),dict(offline=args.offline,network_forbidden=args.offline,stages=execution,success=all(r['status']!='FAIL' for r in execution),download_ledger=json.loads((OUT/'metadata/download_ledger.json').read_text(encoding='utf8')),scope='Resource measurements refer to these CLI stage runs; cached prior expensive computations are not retrospectively profiled.'))
 if any(r['status']=='FAIL' for r in execution):sys.exit(1)
