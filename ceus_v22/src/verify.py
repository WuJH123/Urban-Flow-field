from .common import *
from .readback import run as readback
def run(history=True):
 numeric=readback(OUT);checks=[]
 def record(name,ok,detail=''):checks.append(dict(check=name,passed=bool(ok),detail=str(detail)))
 freeze=json.loads((OUT/'metadata/final_method_freeze.json').read_text(encoding='utf8'));record('frozen value parameters unchanged',sha(OUT/'configs/frozen_value_model.json')==freeze['model_sha256']);record('frozen scientific protocol unchanged',sha(OUT/'configs/protocol.yaml')==freeze['protocol_sha256']);amended={x['file']:x for x in json.loads((OUT/'metadata/post_freeze_environment_and_grid_amendments.json').read_text(encoding='utf8'))}
 for name,expected in freeze['source_sha256'].items():
  actual=sha(OUT/'src'/name);record('method source frozen or explicitly amended',actual==expected or name in amended and actual==amended[name]['new_sha256'],name)
 from datetime import datetime
 frozen=datetime.fromisoformat(freeze['frozen_utc'].replace('Z','+00:00')).timestamp()
 for h in ['H10','H11']:
  p=OUT/f'experiments/city/transient/{h}_ref_dx3_dt1_cfl0.9.npz';record('new history generated after initial method freeze',p.stat().st_mtime>=frozen,h)
 # Inference source interface and execution tests are separate from numerical readback.
 r=subprocess.run([str(ROOT/'.venv-city-v11/Scripts/python.exe'),'-m','unittest','discover','-s','ceus_v22/tests','-v'],cwd=ROOT,capture_output=True,text=True,encoding='utf8');(OUT/'logs/final_unit_tests.log').write_text(r.stdout+'\n'+r.stderr,encoding='utf8');record('algebra and no-truth intervention tests executed',r.returncode==0)
 if history:
  d=pd.read_csv(OUT/'metadata/history_manifest.csv');bad=[row.path for row in d.itertuples() if not (ROOT/row.path).exists() or sha(ROOT/row.path)!=row.sha256];record('v2.1 historical files unchanged',not bad,bad);dump(OUT/'validation/history_postflight.json',dict(files=len(d),mismatches=bad,all_hashes_recomputed=True))
 # Grid comparisons have the same geographic targets and observation schedules.
 g=pd.read_csv(OUT/'tables/grid_value_metrics.csv')
 for (h,st),q in g[g.method=='V2'].groupby(['history','strategy']):
  arrays=[load(OUT/p) for p in q.array_file];base=arrays[0]
  for a in arrays[1:]:
   record('grid fixed coordinates',np.array_equal(a['xy'],base['xy']),(h,st));record('grid fixed area-time target weights',np.array_equal(a['weights'],base['weights']),(h,st));record('grid fixed measurement schedule',np.array_equal(a['obs_nodes'],base['obs_nodes']) and np.array_equal(a['obs_start'],base['obs_start']) and np.array_equal(a['obs_end'],base['obs_end']),(h,st))
 stat=[]
 for p in (OUT/'experiments/city/transient').glob('*.npz'):
  z=load(p);mass=z['mass_balance'];stat.append(dict(file=p.name,sha256=sha(p),cells=len(z['xy']),mass_residual_max_m3=np.max(abs(mass[:,3])),minimum_depth_recorded_m=mass[:,4].min(),maximum_speed_recorded_m_s=mass[:,5].max(),numerical_reference_only=True))
 table(OUT/'tables/numerical_model_diagnostics.csv',stat);table(OUT/'validation/independent_checks.csv',checks);report=dict(numeric=numeric,checks=len(checks),failed=sum(not r['passed'] for r in checks),engineering_verified=not numeric['failed'] and all(r['passed'] for r in checks),scientific_prediction_claim_determined_separately=True,no_physical_truth_certificate=True);dump(OUT/'validation/verification.json',report);print(json.dumps(report));return report
if __name__=='__main__':
 r=run();raise SystemExit(not r['engineering_verified'])
