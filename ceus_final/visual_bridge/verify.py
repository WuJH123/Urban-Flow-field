"""Independent numerical readback. No production imports, no stored PASS reuse."""
from pathlib import Path
import json,hashlib,sys
import numpy as np
import pandas as pd
from scipy import sparse
ROOT=Path(__file__).resolve().parent

def sha(p):
    h=hashlib.sha256()
    with Path(p).open('rb') as f:
        for a in iter(lambda:f.read(1048576),b''):h.update(a)
    return h.hexdigest()

def main():
    checks=[]
    def check(name,ok,value=None):checks.append(dict(check=name,passed=bool(ok),value=value))
    manifest=ROOT/'release_manifest.json'
    if manifest.exists():
        for rel,expected in json.loads(manifest.read_text())['files'].items():
            p=ROOT/rel;check('package_sha:'+rel,p.exists() and sha(p)==expected)
    for table in ['matched_bridge_metrics','operator_calibrated_bridge_metrics','actual_image_strategy_comparison','negative_control_metrics']:
        d=pd.read_csv(ROOT/f'tables/{table}.csv')
        for i,r in d.iterrows():
            with np.load(ROOT/r.prediction_file) as z:p=z['prediction']
            with np.load(ROOT/r.context_file) as z:
                ref=z['reference'];b=z['background'];w=z['weight_'+r.evaluation_support]
            def avg(a):return np.sum(w*a)/w.sum() if w.sum() else np.nan
            e=avg(np.linalg.norm(p-ref,axis=-1));be=avg(np.linalg.norm(b-ref,axis=-1));delta=p-b;eb=ref-b
            vals=dict(EPE=e,background_EPE=be,gain=1-e/be,MSE=avg(np.sum((p-ref)**2,axis=-1)),background_MSE=avg(np.sum(eb**2,axis=-1)),alignment=avg(np.sum(eb*delta,axis=-1)),update_energy=avg(np.sum(delta**2,axis=-1)))
            for k,v in vals.items():check(f'{table}:{i}:{k}',np.isclose(v,r[k],rtol=1e-10,atol=2e-12,equal_nan=True),float(v))
            identity=vals['background_MSE']-vals['MSE']-2*vals['alignment']+vals['update_energy']
            check(f'{table}:{i}:identity',abs(identity)<2e-12 or np.isnan(identity),float(identity))
    # Recompute every observation error using saved sparse H and independent targets.
    for hist in ['H06','H07']:
        for n in [60,120]:
            H=sparse.load_npz(ROOT/f'experiments/{hist}_N{n}_H.npz')
            q=pd.read_parquet(ROOT/f'experiments/{hist}_N{n}_input.parquet')
            with np.load(ROOT/f'experiments/{hist}_source_N{n}_context.npz') as z:ref=z['reference']
            truth=H@ref.reshape(-1,2);actual=q[['u_surface_m_s','v_surface_m_s']].to_numpy()
            a=np.load(ROOT/f'experiments/{hist}_N{n}_observations.npz')
            check(f'{hist}:{n}:actual_measured_values',np.array_equal(actual,a['image_O5']))
            check(f'{hist}:{n}:oracle_H',np.allclose(truth,a['ideal_H_reference'],atol=1e-14))
            check(f'{hist}:{n}:constant_H',np.allclose(H@np.ones(H.shape[1]),1,atol=1e-12))
            e1=actual-truth;e2=a['actual_error_permuted_diagnostic']-truth
            check(f'{hist}:{n}:permutation_same_marginals',np.allclose(np.sort(e1,axis=0),np.sort(e2,axis=0),atol=1e-14))
    # H04 calibration errors and parameters are reconstructed from velocity and H.
    q=pd.read_parquet(ROOT/'experiments/H04_operator_calibration.parquet');H=sparse.load_npz(ROOT/'experiments/H04_calibration_H.npz');z=np.load(ROOT/'experiments/H04_calibration_reference.npz');e=q[['u_surface_m_s','v_surface_m_s']].to_numpy()-H@z['reference'].reshape(-1,2)
    check('calibration_only_H04',set(q.case)=={'C_H04'})
    check('calibration_error_recomputed',np.allclose(e,q[['error_u','error_v']],atol=1e-14))
    m=json.loads((ROOT/'validation/H04_operator_model.json').read_text());bias=np.median(e,axis=0)
    check('calibration_bias',np.allclose(bias,m['bias'],atol=1e-14))
    for bn in m['bins']:
        mask=(q.correlation>=bn['lo'])&(q.correlation<bn['hi']);v=np.maximum(np.mean((e[mask]-bias)**2,axis=0),1e-6)
        check('calibration_bin_'+str(bn['lo']),np.allclose(v,bn['variance'],atol=1e-14))
    # Same blind-node mask across actual-image/replay strategies.
    for hist in ['H06','H07']:
        allnodes=set()
        for frac in [0.,.5,1.]:
            H=sparse.load_npz(ROOT/f'experiments/strategy_{hist}_p{frac:g}_H.npz');q=pd.read_parquet(ROOT/f'experiments/strategy_{hist}_p{frac:g}_input.parquet')
            nfixed=q.clip_id.str.contains('_FIXED_').sum()
            check(f'strategy:{hist}:{frac}:budget',len(q)==60 and nfixed==round(60*(1-frac)))
            allnodes.update((H.indices%115).tolist())
        for kind in ['source','amplitude','delay','roughness']:
            z=np.load(ROOT/f'experiments/strategy_{hist}_{kind}_context.npz');w=z['weight_common_unobserved']
            check(f'strategy:{hist}:{kind}:common_blind_mask',not np.any(w[:,sorted(allnodes)]))
    inc=pd.read_csv(ROOT/'tables/image_specific_increment.csv')
    for i,r in inc.iterrows():
        z=np.load(ROOT/r.context_file);ref=z['reference'];w=z['weight_'+r.evaluation_support]
        a=np.load(ROOT/r.image_prediction)['prediction'];c=np.load(ROOT/r.noimage_prediction)['prediction'];d=a-c
        avg=lambda x:np.sum(w*x)/w.sum() if w.sum() else np.nan
        gain=avg(np.sum((c-ref)**2,axis=-1)-np.sum((a-ref)**2,axis=-1));align=avg(np.sum((ref-c)*d,axis=-1));energy=avg(np.sum(d*d,axis=-1))
        for key,value in [('increment_MSE',gain),('increment_alignment',align),('increment_energy',energy)]:check(f'increment:{i}:{key}',np.isclose(r[key],value,atol=2e-12,rtol=1e-10,equal_nan=True))
    # Source inputs unchanged when running in the original workspace. Optional in isolated package.
    repo=ROOT.parents[1];freeze=json.loads((ROOT/'validation/input_freeze.json').read_text());external=0
    for rel,expected in freeze['inputs'].items():
        p=repo/rel
        if p.exists():check('input_sha:'+rel,sha(p)==expected);external+=1
    out=dict(status='PASS' if all(c['passed'] for c in checks) else 'FAIL',checks=len(checks),failed=sum(not c['passed'] for c in checks),source_inputs_rehashed=external,isolated_product_readback=external==0,details=checks)
    (ROOT/'validation').mkdir(exist_ok=True);(ROOT/'validation/independent_readback.json').write_text(json.dumps(out,indent=2),encoding='utf8')
    (ROOT/'validation/independent_readback_summary.json').write_text(json.dumps({k:v for k,v in out.items() if k!='details'},indent=2),encoding='utf8')
    print(json.dumps({k:v for k,v in out.items() if k!='details'}));return 0 if out['failed']==0 else 1

if __name__=='__main__':sys.exit(main())
