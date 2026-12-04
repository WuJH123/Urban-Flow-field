"""Additive H04-only operator-error calibration; test measurements untouched."""
from run import *

def main():
    register(OUT/'protocol_support_extension.json')
    frozen={'protocol_sha256':sha(OUT/'protocol_support_extension.json'),'utc':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),'code_sha256':sha(__file__)}
    path=OUT/'validation/operator_extension_freeze.json'
    if path.exists(): assert json.loads(path.read_text())['protocol_sha256']==frozen['protocol_sha256']
    else: dump(path,frozen)
    old=json.loads((ROOT/'ceus_v22/configs/frozen_value_model.json').read_text())
    dev=pd.read_parquet(ROOT/'ceus_v21/experiments/attribution/development_residuals.parquet');dev=dev[dev.tier=='O5'].reset_index(drop=True)
    h=load(ROOT/'city_production_v11/rive_de_gier/transient/C_H04_dx3_dt1_cfl0.9.npz')
    ids=np.arange(len(h['xy']))[::int(np.ceil(len(h['xy'])/120))];xy=h['xy'][ids];ts=np.arange(0,181,2.);ref=h['values'][np.searchsorted(h['times'],ts)][:,ids,2:4].astype(float)
    geometry=map_geometry(); H,d=observation_operator(dev,xy,ts,geometry)
    e=d[['u_surface_m_s','v_surface_m_s']].to_numpy()-H@ref.reshape(-1,2)
    sparse.save_npz(OUT/'experiments/H04_calibration_H.npz',H)
    np.savez_compressed(OUT/'experiments/H04_calibration_reference.npz',reference=ref,xy=xy,times=ts)
    material=d[['u_surface_m_s','v_surface_m_s']].to_numpy()-d[['reference_u','reference_v']].to_numpy()
    bias=np.median(e,axis=0);bins=[]
    for lo,hi in [(0,.6),(.6,.8),(.8,1.01)]:
        mask=(d.correlation>=lo)&(d.correlation<hi)
        bins.append(dict(lo=lo,hi=hi,n=int(mask.sum()),variance=np.maximum(np.mean((e[mask]-bias)**2,axis=0),1e-6).tolist()))
    shared=d.assign(eu=e[:,0],ev=e[:,1]).groupby('clip_id')[['eu','ev']].mean().to_numpy().var(axis=0)
    model=dict(old,bias=bias.tolist(),variance=np.maximum(np.mean((e-bias)**2,axis=0),1e-6).tolist(),shared=np.maximum(shared,1e-6).tolist(),bins=bins,training='H04 O5 operator-consistent residual only; retrospective additive diagnostic')
    dump(OUT/'validation/H04_operator_model.json',model)
    d=d.copy();d['error_u']=e[:,0];d['error_v']=e[:,1];d.to_parquet(OUT/'experiments/H04_operator_calibration.parquet',index=False)
    dump(OUT/'validation/H04_error_definition_audit.json',dict(n_material=len(dev),n_operator=len(d),material_EPE=np.linalg.norm(material,axis=-1).mean(),operator_EPE=np.linalg.norm(e,axis=-1).mean(),mean_operator_minus_material=np.linalg.norm(e-material,axis=-1).mean(),training_history='H04',test_used=False))
    rows=[]
    for hist in ['H06','H07']:
        qfull=pd.read_parquet(ROOT/f'ceus_v21/experiments/attribution/CEUS_{hist}_O5_common_frozen_v20_input.parquet');qfull['original_index']=np.arange(len(qfull)); donor=np.empty((len(qfull),2));rng=np.random.default_rng(23051)
        for clip in sorted(qfull.clip_id.unique()):
            jj=np.flatnonzero(qfull.clip_id.to_numpy()==clip);sample=d[d.clip_id==rng.choice(sorted(d.clip_id.unique()))];start=int(rng.integers(max(1,len(sample)-len(jj)))); donor[jj]=sample.iloc[start:start+len(jj)][['error_u','error_v']].to_numpy()
        for N in [60,120]:
            q=pd.read_parquet(OUT/f'experiments/{hist}_N{N}_input.parquet');H=sparse.load_npz(OUT/f'experiments/{hist}_N{N}_H.npz');R=noise(q,model,True)
            context=load(OUT/f'experiments/{hist}_source_N{N}_context.npz');xy,ts,ref=context['xy'],context['times'],context['reference'];ker=kernels(H,xy,ts,geometry[1],model)
            truth=H@ref.reshape(-1,2);ys=dict(image_O5=q[['u_surface_m_s','v_surface_m_s']].to_numpy(),ideal_H_reference=truth,H04_operator_replay=truth+donor[q.original_index.to_numpy(int)])
            np.savez_compressed(OUT/f'experiments/{hist}_N{N}_operator_observations.npz',**ys)
            native=load(ROOT/f'ceus_v22/experiments/city/transient/{hist}_ref_dx3_dt1_cfl0.9.npz');_,ii=cKDTree(native['xy']).query(xy);ti=np.searchsorted(native['times'],ts);ens={}
            for kind in ['amplitude','delay','roughness']:
                ens[kind]=np.stack([load(ROOT/f'ceus_v22/experiments/city/transient/{hist}_{kind}_m{j}_dx3_dt1_cfl0.9.npz')['values'][ti][:,ii,2:4].astype(float) for j in [0,1,2]])
            allens=np.concatenate(list(ens.values()),axis=0);ens['source']=allens-allens.mean(0)+context['background'][None]
            for kind in ['source','amplitude','delay','roughness']:
                c=load(OUT/f'experiments/{hist}_{kind}_N{N}_context.npz');bg=c['background'];K=ensemble_gains(H,ens[kind],ker,R,model)
                for label,y in ys.items():
                    pred=apply(K,H,bg,y,model['bias']);token=f'{hist}_{kind}_N{N}_operator_calibrated_{label}';np.savez_compressed(OUT/f'experiments/{token}.npz',prediction=pred)
                    for support in ['full','time_near_10s','unobserved_nodes']:
                        rows.append(dict(history=hist,background=kind,N=N,engine='ensemble_operator_H04_R',observation=label,evaluation_support=support,prediction_file=f'experiments/{token}.npz',context_file=f'experiments/{hist}_{kind}_N{N}_context.npz',**metrics(pred,ref,bg,c['weight_'+support])))
            print('OPERATOR',hist,N,flush=True)
    pd.DataFrame(rows).to_csv(OUT/'tables/operator_calibrated_bridge_metrics.csv',index=False)

if __name__=='__main__':main()
