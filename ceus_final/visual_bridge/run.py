"""Finite retrospective matched-support bridge; no test-dependent tuning."""
import os
os.environ['OPENBLAS_NUM_THREADS'] = '1'
os.environ['OMP_NUM_THREADS'] = '1'
import sys, json, hashlib, time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import numpy as np
import pandas as pd
from scipy import sparse, linalg
from scipy.sparse.linalg import splu
from scipy.spatial import cKDTree
from ceus_v2.src.fusion import observation_operator, map_geometry, graph_precision
from ceus_v21.src.attribution import solve_detailed
from ceus_v22.src.value_core import geometry_cache

OUT = Path(__file__).resolve().parent
INPUTS = {}

def sha(p):
    h = hashlib.sha256()
    with Path(p).open('rb') as f:
        for b in iter(lambda: f.read(1048576), b''): h.update(b)
    return h.hexdigest()

def register(p):
    p = Path(p); INPUTS[p.relative_to(ROOT).as_posix()] = sha(p)
    return p

def load(p):
    with np.load(register(p)) as z: return {k: z[k] for k in z.files}

def dump(p, value):
    Path(p).write_text(json.dumps(value, indent=2, ensure_ascii=False, default=lambda x: x.item() if hasattr(x, 'item') else str(x)), encoding='utf8')

def noise(q, model, common):
    n = len(q); out = []
    same = q.clip_id.to_numpy()[:, None] == q.clip_id.to_numpy()[None, :]
    for c in range(2):
        rv = np.full(n, model.get('variance', [1., 1.])[c], dtype=float)
        for bn in model['bins']:
            rv[(q.correlation >= bn['lo']) & (q.correlation < bn['hi'])] = bn['variance'][c]
        sv = model['shared' if common else 'shared_variance'][c]
        out.append(np.diag(rv) + sv * same)
    return out

def kernels(H, xy, ts, dom, model):
    """Compute (Ct tensor Cs) H.T without a full state covariance matrix."""
    cs = geometry_cache(xy, dom, model['spatial_length_m'])['topology']
    ct = np.exp(-abs(ts[:, None] - ts[None, :]) / model['time_length_s'])
    a = H.T.toarray().reshape(len(ts), len(xy), H.shape[0])
    a = np.einsum('ij,jkn->ikn', ct, a, optimize=True)
    a = np.einsum('ij,tjn->tin', cs, a, optimize=True).reshape(H.shape[1], H.shape[0])
    return a

def ensemble_gains(H, ens, kernel, R, model):
    out = []
    for c in range(2):
        a = ens[..., c].reshape(len(ens), -1); a = a - a.mean(0)
        oa = (H @ a.T).T
        den = max(len(a) - 1, 1); s = model['ensemble_shrinkage']
        v = max(float(np.mean(a*a)), 1e-6)
        bto = (1-s) * a.T @ oa / den + s*v*kernel
        bss = H @ bto
        out.append(linalg.solve(bss + R[c] + np.eye(len(R[c]))*1e-8, bto.T, assume_a='pos').T)
    return out

def apply(K, H, bg, y, bias):
    # Reference is deliberately absent from the update interface.
    flat = bg.reshape(-1, 2); innovation = y - H @ flat - np.asarray(bias)
    return (flat + np.column_stack([K[c] @ innovation[:, c] for c in range(2)])).reshape(bg.shape)

def weighted(a, w): return float(np.sum(a*w)/np.sum(w)) if np.sum(w) else np.nan

def metrics(pred, ref, bg, w):
    delta = pred-bg; error = ref-bg
    be = weighted(np.linalg.norm(error, axis=-1), w)
    pe = weighted(np.linalg.norm(pred-ref, axis=-1), w)
    bms = weighted(np.sum(error**2, axis=-1), w)
    pms = weighted(np.sum((pred-ref)**2, axis=-1), w)
    a = weighted(np.sum(error*delta, axis=-1), w)
    e = weighted(np.sum(delta**2, axis=-1), w)
    return dict(background_EPE=be, EPE=pe, gain=1-pe/be if be else np.nan,
                background_MSE=bms, MSE=pms, alignment=a, update_energy=e,
                MSE_gain=(bms-pms)/bms if bms else np.nan,
                identity_residual=(bms-pms)-(2*a-e),
                alignment_cosine=a/np.sqrt(bms*e) if bms*e>0 else np.nan)

def replay(q, dev):
    # Preserve contiguous donor clip sequences; same mapping for both N values.
    out = np.empty((len(q), 2)); rng = np.random.default_rng(23051)
    for clip in sorted(q.clip_id.unique()):
        ids = np.flatnonzero(q.clip_id.to_numpy()==clip)
        donor = dev[dev.clip_id==rng.choice(sorted(dev.clip_id.unique()))]
        start = int(rng.integers(max(1, len(donor)-len(ids))))
        d = donor.iloc[start:start+len(ids)]
        out[ids] = d[['u_surface_m_s','v_surface_m_s']].to_numpy()-d[['reference_u','reference_v']].to_numpy()
    return out

def main():
    for d in ['experiments','tables','reports','validation','figures']: (OUT/d).mkdir(exist_ok=True)
    protocol = json.loads(register(OUT/'protocol.json').read_text())
    source_model = json.loads(register(ROOT/'ceus_v2/configs/frozen_fusion_model.json').read_text())
    model = json.loads(register(ROOT/'ceus_v22/configs/frozen_value_model.json').read_text())
    dev = pd.read_parquet(register(ROOT/'ceus_v21/experiments/attribution/development_residuals.parquet'))
    dev = dev[dev.tier=='O5'].reset_index(drop=True)
    geometry = map_geometry(); dom = geometry[1]
    register(ROOT/'city_production_v11/rive_de_gier/spatial/model_buildings.npz')
    register(ROOT/'city_production_v11/rive_de_gier/transient/domain_geometry.json')
    contexts = {}; obs = {}; audits = []
    # Complete input registry and freeze BEFORE new outcome computation.
    for h in protocol['histories']:
        z = load(ROOT/f'ceus_v21/experiments/attribution/CEUS_{h}_target.npz')
        q = pd.read_parquet(register(ROOT/f'ceus_v21/experiments/attribution/CEUS_{h}_O5_common_frozen_v20_input.parquet'))
        native = load(ROOT/f'ceus_v22/experiments/city/transient/{h}_ref_dx3_dt1_cfl0.9.npz')
        dist, ids = cKDTree(native['xy']).query(z['xy']); ti = np.searchsorted(native['times'], z['times'])
        match = np.max(abs(native['values'][ti][:,ids,2:4]-z['reference']))
        assert match == 0 and dist.max()==0
        backgrounds = {}; ensembles = {}
        for kind in ['amplitude','delay','roughness']:
            members=[]
            for j in [0,1,2]:
                a=load(ROOT/f'ceus_v22/experiments/city/transient/{h}_{kind}_m{j}_dx3_dt1_cfl0.9.npz')
                assert np.array_equal(a['xy'],native['xy'])
                members.append(a['values'][ti][:,ids,2:4].astype(float))
            ensembles[kind]=np.stack(members); backgrounds[kind]=members[0]
        backgrounds['source']=z['background'].astype(float)
        allens=np.concatenate(list(ensembles.values()),axis=0)
        ensembles['source']=allens-allens.mean(0)+backgrounds['source'][None]
        contexts[h]=(z,backgrounds,ensembles); obs[h]=q
        audits.append(dict(history=h,reference_max_abs_difference=match,native_node_max_distance=dist.max(),n_queries=len(q),time_start=q.t_start_s.min(),time_end=q.t_end_s.max(),n_clips=q.clip_id.nunique()))
    frozen=dict(frozen_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),protocol_sha256=sha(OUT/'protocol.json'),code_sha256=sha(__file__),inputs=INPUTS)
    if (OUT/'validation/input_freeze.json').exists():
        previous=json.loads((OUT/'validation/input_freeze.json').read_text())
        assert previous['protocol_sha256']==frozen['protocol_sha256'] and previous['inputs']==frozen['inputs'], 'Frozen inputs changed'
    else:dump(OUT/'validation/input_freeze.json',frozen)
    rows=[]; errors=[]; checks=[]
    for h,(z,backgrounds,ensembles) in contexts.items():
        xy,ts,ref=z['xy'],z['times'],z['reference'].astype(float); nt,nx,_=ref.shape
        qfull=obs[h].copy().reset_index(drop=True); qfull['original_index']=np.arange(len(qfull))
        donor_error=replay(qfull,dev)
        for N in protocol['counts']:
            sel=np.random.default_rng(protocol['selection_seed']).permutation(len(qfull))[:N]
            q=qfull.iloc[sel].reset_index(drop=True)
            H,q=observation_operator(q,xy,ts,geometry)
            assert len(q)==N
            truth=H@ref.reshape(-1,2); actual=q[['u_surface_m_s','v_surface_m_s']].to_numpy()
            material=q[['reference_u','reference_v']].to_numpy(); err=actual-truth
            perm=np.random.default_rng(23051).permutation(N)
            ys=dict(image_O5=actual,ideal_H_reference=truth,H04_material_replay=truth+donor_error[q.original_index.to_numpy(int)],actual_error_permuted_diagnostic=truth+err[perm])
            for label,y in ys.items():
                errors.append(dict(history=h,N=N,observation=label,operator_EPE=np.linalg.norm(y-truth,axis=-1).mean(),material_EPE=np.linalg.norm(y-material,axis=-1).mean(),mean_error_u=(y-truth)[:,0].mean(),mean_error_v=(y-truth)[:,1].mean(),geometry_support_discrepancy=np.linalg.norm(material-truth,axis=-1).mean(),location_error_m=np.linalg.norm(q[['world_x_m','world_y_m']].to_numpy()-q[['true_x_m','true_y_m']].to_numpy(),axis=-1).mean()))
            q.to_parquet(OUT/f'experiments/{h}_N{N}_input.parquet',index=False)
            sparse.save_npz(OUT/f'experiments/{h}_N{N}_H.npz',H)
            np.savez_compressed(OUT/f'experiments/{h}_N{N}_observations.npz',**ys)
            Rs=noise(q,source_model,False); Rc=noise(q,model,True)
            L,_=graph_precision(xy,ts,geometry)
            P=(sparse.eye(nt*nx)+.1*L)/source_model['background_variance']
            Bto=splu(P.tocsc()).solve(H.T.toarray()); Bss=H@Bto
            sparse_gains={key:[linalg.solve(Bss+R[c],Bto.T,assume_a='pos').T for c in range(2)] for key,R in [('source_sparse',Rs),('sparse_common_R',Rc)]}
            kernel=kernels(H,xy,ts,dom,model)
            weights=z['weight']*z['wet']; near=np.zeros(nt,bool)
            for t in q.time_s:near|=abs(ts-t)<=10
            # Exclude all state nodes represented by any H row, not only a nearest node.
            unseen=np.ones(nx,bool); unseen[np.unique(H.indices%nx)]=False
            evalw=dict(full=weights,time_near_10s=weights*near[:,None],unobserved_nodes=weights*unseen[None])
            for kind,bg in backgrounds.items():
                gains=dict(sparse_gains,ensemble_common_R=ensemble_gains(H,ensembles[kind],kernel,Rc,model))
                context_file=f'{h}_{kind}_N{N}_context.npz'
                np.savez_compressed(OUT/'experiments'/context_file,reference=ref,background=bg,xy=xy,times=ts,**{f'weight_{k}':v for k,v in evalw.items()})
                for engine,K in gains.items():
                    bias=source_model['bias'] if engine=='source_sparse' else model['bias']
                    for label,y in ys.items():
                        pred=apply(K,H,bg,y,bias); token=f'{h}_{kind}_N{N}_{engine}_{label}'
                        np.savez_compressed(OUT/f'experiments/{token}.npz',prediction=pred)
                        for support,w in evalw.items():
                            rows.append(dict(history=h,background=kind,N=N,engine=engine,observation=label,evaluation_support=support,prediction_file=f'experiments/{token}.npz',context_file=f'experiments/{context_file}',**metrics(pred,ref,bg,w)))
                if kind=='source':
                    legacybg=np.zeros((nt,nx,4)); legacybg[:,:,2:4]=bg
                    p,diagnostic=solve_detailed(H,q,legacybg,xy,ts,source_model)
                    exact=apply(sparse_gains['source_sparse'],H,bg,actual,source_model['bias'])
                    checks.append(dict(history=h,N=N,max_abs_legacy_difference=np.max(abs(p-exact)),cg_info=[v['cg_info'] for v in diagnostic]))
            print(h,N,'completed',flush=True)
    pd.DataFrame(rows).to_csv(OUT/'tables/matched_bridge_metrics.csv',index=False)
    pd.DataFrame(errors).to_csv(OUT/'tables/observation_error_comparison.csv',index=False)
    pd.DataFrame(audits).to_csv(OUT/'tables/reference_support_audit.csv',index=False)
    dump(OUT/'validation/legacy_reproduction.json',checks)
    print('COMPLETE',len(rows),'metric rows',flush=True)

if __name__=='__main__':main()
