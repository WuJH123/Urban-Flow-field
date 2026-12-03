"""Independent numerical readback. Does not import production or trust PASS fields.
Usable on an extracted release: python readback.py <release-root>.
"""
from pathlib import Path
import numpy as np,pandas as pd,json,sys

def run(root):
 root=Path(root);checks=[];recalculated=[]
 def check(name,condition,detail=''):
  checks.append(dict(check=name,pass_=bool(condition),detail=str(detail)))
 def close(name,a,b):check(name,np.isclose(a,b,rtol=2e-6,atol=2e-9),f'{a} versus {b}')
 def epe(p,r,m,w=None):
  e=np.linalg.norm(p-r,axis=-1);return np.average(e[m],weights=None if w is None else w[m])
 liege=pd.read_csv(root/'tables/liege_layout_fusion_metrics.csv')
 for row in liege.itertuples():
  f=root/f'experiments/liege_fusion/{row.layout}_{row.task}_{row.alpha_case}.npz'
  with np.load(f) as z:
   m=z['test_mask'];ids=z['observation_ids'];xy=z['xy'];v=epe(z[row.method],z['reference'],m,z['area']);base=epe(z['background'],z['reference'],m,z['area']);close('liege EPE',v,row.EPE);close('liege gain',1-v/base,row.gain)
   check('liege disjoint',not m[ids].any());distance=np.linalg.norm(xy[ids,None]-xy[m][None],axis=-1).min();check('PIV support gap',distance>.04-1e-10,distance)
  recalculated.append(dict(family='liege',experiment=f.stem,method=row.method,EPE=v))
 bfh=pd.read_csv(root/'tables/bfh_temporal_holdout_metrics.csv')
 for row in bfh.itertuples():
  f=root/f'experiments/bfh_fusion/{row.case.split("_")[0]}_a{row.alpha:.3f}_{row.block_start}_r{row.revisit_s}_{row.observations}_{row.mode}.npz'
  with np.load(f) as z:
   m=z['test_mask'];r=z['reference'];p=z[row.method];ids=z['observation_ids'];v=abs(p[m]-r[m]).mean();base=abs(z['background'][m]-r[m]).mean();close('BFH MAE',v,row.EPE);close('BFH gain',1-v/base,row.gain);check('BFH no overlap',not np.any((z['time'][ids]+1>=row.block_start)&(z['time'][ids]-1<=row.block_end)))
  recalculated.append(dict(family='bfh',experiment=f.stem,method=row.method,EPE=v))
 attr=pd.read_csv(root/'tables/observation_error_attribution.csv')
 for row in attr.itertuples():
  key=f'{row.case}_{row.tier}_{row.support}_{row.treatment}'
  with np.load(root/f'experiments/attribution/{row.case}_target.npz') as z,np.load(root/f'experiments/attribution/{key}.npz') as p:
   v=epe(p['prediction'],z['reference'],z['wet'],z['weight']);close('attribution EPE',v,row.fusion_EPE)
  q=pd.read_parquet(root/f'experiments/attribution/{key}_input.parquet');check('positive observation duration',bool((q.t_end_s>q.t_start_s).all()))
  recalculated.append(dict(family='attribution',experiment=key,method=row.treatment,EPE=v))
 for tab,prefix in [('city_joint_gain_response.csv','response'),('independent_validation_metrics.csv','independent')]:
  d=pd.read_csv(root/'tables'/tab)
  for row in d.itertuples():
   key=f'{prefix}_{row.case}_{row.strategy}_r{row.revisit_s}_{row.error_structure}_{row.error_scale:g}'
   with np.load(root/f'experiments/gain_response/{key}.npz') as z:
    v=epe(z['prediction'],z['reference'],z['wet_evaluation'],z['weight']);close('city EPE',v,row.EPE)
   q=pd.read_parquet(root/f'experiments/gain_response/{key}_input.parquet');check('matched120 budget',len(q)==120,(key,len(q)));check('no reference wet in inference declaration',not row.reference_wet_used_in_inference)
   recalculated.append(dict(family=prefix,experiment=key,method='topology',EPE=v))
 d=pd.read_csv(root/'tables/independent_image_chain_metrics.csv')
 for row in d[d['mode'].isin(['frozen_v20','development_error_revision'])].itertuples():
  with np.load(root/f'experiments/independent_validation/{row.case}_image_predictions.npz') as z:
   v=epe(z[row.mode],z['reference'],z['wet'],z['weight']);close('independent image EPE',v,row.EPE_m_s)
  recalculated.append(dict(family='independent_image',experiment=row.case,method=row.mode,EPE=v))
 ident=pd.read_csv(root/'tables/scalar_error_correlation_identity.csv');check('scalar covariance identity',np.allclose(ident.direct_M_a,ident.formula_M_a,rtol=1e-10,atol=1e-12));diag=pd.read_csv(root/'tables/objective_term_diagnostics.csv');check('CG converged',bool((diag.cg_info==0).all()));check('normal equations residual',bool((diag.normal_relative_residual<2e-7).all()),diag.normal_relative_residual.max())
 check('all errors finite',all(np.isfinite(r['EPE']) for r in recalculated))
 out=root/'validation';out.mkdir(exist_ok=True);pd.DataFrame(checks).to_csv(out/'independent_readback_checks.csv',index=False);pd.DataFrame(recalculated).to_csv(out/'recomputed_metrics.csv',index=False);result=dict(checks=len(checks),failed=sum(not c['pass_'] for c in checks),numeric_metrics_recomputed=len(recalculated),scope='actual stored predictions and reference arrays, not a rerun of image algorithms or metrology validation');(out/'independent_readback.json').write_text(json.dumps(result,indent=2),encoding='utf8');print(json.dumps(result));return result

if __name__=='__main__':
 result=run(sys.argv[1] if len(sys.argv)>1 else Path(__file__).resolve().parents[1]);sys.exit(bool(result['failed']))
