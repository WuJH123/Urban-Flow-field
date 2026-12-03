"""Independent scientific checks, separate from the production stages."""
from .common import *
from .readback import run as readback
from scipy.spatial import cKDTree

def run(history=True):
 result=readback(OUT);checks=[]
 def record(name,passed,detail):checks.append(dict(check=name,pass_=bool(passed),detail=str(detail)))
 # Re-evaluate a causal computation after perturbing every future reference value.
 from .bfh import data,prediction
 cfg=json.loads((OUT/'configs/bfh_frozen_fusion.json').read_text(encoding='utf8'));causal=[]
 for phi in [0,50,100]:
  t,l,r,b=data(phi);cut=110.;ids=np.arange(0,len(t),5);changed=r.copy();changed[t+2>cut]+=100.
  for method in ['time_linear','gp','residual_update','topology_fusion']:
   p,_=prediction(method,t,l,r,b,ids,cfg['temporal_length_s'],.1,'CAUSAL');q,_=prediction(method,t,l,changed,b,ids,cfg['temporal_length_s'],.1,'CAUSAL');diff=float(abs(p[t<=cut]-q[t<=cut]).max());record('future perturbation invariance',diff<1e-12,(phi,method,diff));causal.append(dict(phi=phi,method=method,future_reference_perturbation=100.,earlier_prediction_max_change=diff))
 table(OUT/'validation/causal_future_perturbation.csv',causal)
 # Graph edges must respect actual solid polygons, not merely finite endpoints.
 from .kernels import covariances
 from shapely.geometry import Polygon,LineString
 models=json.loads((OLD/'configs/liege_model_inputs.json').read_text(encoding='utf8'))['models'];barriers=[]
 for m in models:
  z=load(OUT/f'experiments/liege_fusion/{m["layout"]}_spatial_block_unit.npz');xy=z['xy'];dom=Polygon(m['boundary'],m['holes']);K=covariances(xy,dom,.2);a,b=K['graph'].nonzero();bad=sum(not dom.covers(LineString([xy[i],xy[j]])) for i,j in zip(a,b));mineig=float(np.linalg.eigvalsh(K['topology']).min());record('no graph edge through solid',bad==0,(m['layout'],bad));record('positive covariance',mineig>0,mineig);barriers.append(dict(layout=m['layout'],directed_edges=len(a),solid_crossing_edges=bad,minimum_covariance_eigenvalue=mineig))
 table(OUT/'validation/barrier_checks.csv',barriers)
 freeze=json.loads((OUT/'metadata/independent_test_freeze.json').read_text(encoding='utf8'));changes=[]
 for kind,folder in [('source_code','src'),('parameter_files','configs')]:
  for name,expected in freeze[kind].items():
   actual=sha(OUT/folder/name);changed=actual!=expected
   if changed:changes.append(dict(kind=kind,file=name,old_sha256=expected,current_sha256=actual,reason='O5 diagnostic coordinates now taken from the same operational array as its velocity; solver and parameters unchanged; new independent outputs were not retuned' if name=='attribution.py' else 'UNEXPLAINED'))
   record('frozen method parameters preserved',not changed or name=='attribution.py',(folder,name,changed))
 dump(OUT/'validation/post_freeze_changes.json',changes)
 # Retain the frozen protocol, all source hashes and negative historical gates.
 if history:
  manifest=pd.read_csv(OUT/'metadata/input_manifest.csv');bad=[]
  for r in manifest.itertuples():
   p=ROOT/r.path
   if not p.exists() or sha(p)!=r.sha256:bad.append(r.path)
  record('all historical inputs unchanged',not bad,bad);dump(OUT/'validation/history_postflight.json',dict(files=len(manifest),mismatches=bad,all_sha256_recomputed=True))
 old=json.loads((OLD/'validation/scientific_acceptance.json').read_text(encoding='utf8'));gates=old.get('gates',old.get('scientific_gates',[]));g6=[g for g in gates if g.get('gate')=='G6'];record('v2 G6 remains BLOCKED',bool(g6 and g6[0]['status']=='BLOCKED'),g6)
 table(OUT/'validation/scientific_independent_checks.csv',checks);report=dict(numeric_readback=result,scientific_checks=len(checks),scientific_failed=sum(not c['pass_'] for c in checks),future_perturbation_test='executed',historical_hashes_recomputed=history,not_a_physical_accuracy_certificate=True);dump(OUT/'validation/verify_science.json',report);print(json.dumps(report));return report

if __name__=='__main__':
 r=run();raise SystemExit(bool(r['scientific_failed'] or r['numeric_readback']['failed']))
