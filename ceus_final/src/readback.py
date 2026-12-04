"""Standalone array re-computation. No production-module imports or PASS-field trust."""
from pathlib import Path
import numpy as np,pandas as pd,json,sys,uuid,os,time

def run(root):
    root=Path(root).resolve();out=root/'ceus_final';checks=[];metrics=[];cached={}
    def get(p):
        p=Path(p)
        if p not in cached:
            with np.load(p,allow_pickle=False) as f:cached[p]={k:f[k] for k in f.files}
        return cached[p]
    def check(name,ok,detail=''):checks.append(dict(check=name,passed=bool(ok),detail=str(detail)))
    def close(name,a,b):check(name,np.isclose(a,b,atol=3e-9,rtol=3e-6),f'{a};{b}')
    for filename in ['mechanism_decomposition_all_cases','independent_geospatial_validation','grid_robustness_final']:
        df=pd.read_csv(out/'tables'/f'{filename}.csv',low_memory=False)
        previous=None
        for rr in df.to_dict('records'):
            rel=rr['array_file'].replace('\\','/');p=root/rel if rel.startswith(('ceus_v22/','ceus_v21/')) else out/rel
            if p!=previous:cached.clear();previous=p
            z=get(p);method=rr['method'];source=rr.get('source','')
            if source=='O0_O5_and_interaction_arrays':
                zt=get(p.parent/(rr['history']+'_target.npz'));b=zt['background'];ref=zt['reference'];pred=z['prediction'];w=zt['weight']*zt['wet']
            else:
                b=z['background'];ref=z['reference'];pred=z[method];w=z.get('weights',z.get('area',np.ones_like(ref)))
                if source=='liege_full_support':w=z['area']*z['test_mask']
                if source=='bfh_full_support':
                    t=z['time'];m=z['location']==rr['location'];peak=t[np.flatnonzero(m)[np.argmax(ref[m])]];st=rr['stage'];w=m&(np.ones(len(t),bool) if st=='full' else t<peak-10 if st=='rising' else abs(t-peak)<=10 if st=='peak' else t>peak+10)
            ref=ref.astype(float);b=b.astype(float);pred=pred.astype(float);r=ref-b;err=pred-ref;upd=pred-b
            if ref.ndim==1:r=r[:,None];err=err[:,None];upd=upd[:,None]
            good=np.isfinite(r).all(-1)&np.isfinite(err).all(-1)&(w>0);w=w[good]/w[good].sum();r=r[good];err=err[good];upd=upd[good];B=np.sum(w*np.einsum('ij,ij->i',r,r));P=np.sum(w*np.einsum('ij,ij->i',err,err));D=np.sum(w*np.einsum('ij,ij->i',upd,upd));C=np.sum(w*np.einsum('ij,ij->i',r,upd));e=np.sum(w*np.linalg.norm(err,axis=1));be=np.sum(w*np.linalg.norm(r,axis=1))
            close('array-derived EPE',e,rr['EPE']);close('array-derived squared gain',B-P,rr['absolute_squared_gain_m2_s2']);close('direct versus inner-product identity',B-P,2*C-D)
            if B>0:close('array-derived q',np.sqrt(D/B),rr['q'])
            if B*D>0:close('array-derived alignment',C/np.sqrt(B*D),rr['alignment'])
            metrics.append(dict(table=filename,array_file=rel,method=method,EPE=e,EPE_gain=1-e/be if be else np.nan,squared_gain=B-P))
        cached.clear()
    for rr in pd.read_csv(out/'tables/identifiability_anchor_experiments.csv').to_dict('records'):
        z=get(out/rr['array_file']);D=z['design'];A=z['anchor'];check('original two-dimensional nullity',D.shape[1]-np.linalg.matrix_rank(D)==rr['nullity_without']);check('anchor rank on actual matrix',D.shape[1]-np.linalg.matrix_rank(np.r_[D,A])==rr['nullity_after']);close('null-space residual',np.linalg.norm(D@z['null_space']),0);sol=np.linalg.lstsq(z['weighted_design'],z['weighted_observation'],rcond=None)[0];close('independent state RMSE',np.sqrt(np.mean((sol[:120]-z['truth'][:120])**2)),rr['state_RMSE'])
        if isinstance(rr.get('noise_array_file'),str):
            m=get(out/rr['noise_array_file']);s=np.linalg.lstsq(m['design'],m['observations'],rcond=None)[0];rm=np.sqrt(np.mean((s[:120]-m['truth'][:120,None])**2,axis=0));close('independent 32-noise replicate mean',rm.mean(),rr['state_RMSE_noise_mean'])
        cached.clear()
    for rr in pd.read_csv(out/'tables/independent_image_chain.csv').to_dict('records'):
        z=get(out/rr['array_file']);v=z['valid'];close('actual image-chain EPE',np.mean(np.linalg.norm(z[rr['method']]-z['reference'],axis=1)[v]),rr['EPE']);check('image count',v.sum()==rr['n'])
    # A failed external image acquisition must never acquire a numeric accuracy claim.
    ext=pd.read_csv(out/'tables/external_mobile_velocity_comparison.csv');check('unacquired external velocity remains undefined',ext.EPE_m_s.isna().all())
    report=dict(checks=len(checks),failed=sum(not x['passed'] for x in checks),actual_losses=len(metrics),run_id=uuid.uuid4().hex,pid=os.getpid(),time_unix_s=time.time(),root=str(root),scope='independent loss/identity/rank/anchor/image readback; no claim of independent physical truth or predictor reimplementation')
    (out/'validation').mkdir(exist_ok=True);pd.DataFrame(checks).to_csv(out/'validation/final_readback_checks.csv',index=False);pd.DataFrame(metrics).to_csv(out/'validation/recomputed_losses.csv',index=False);(out/'validation/final_readback.json').write_text(json.dumps(report,indent=2),encoding='utf8');print(json.dumps(report));return report
if __name__=='__main__':sys.exit(bool(run(sys.argv[1] if len(sys.argv)>1 else Path(__file__).resolve().parents[2])['failed']))
