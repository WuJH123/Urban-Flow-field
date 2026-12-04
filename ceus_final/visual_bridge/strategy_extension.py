"""Actual-image vs residual-replay strategy comparison with equal accepted N."""
from run import *

def main():
    dump(OUT/'validation/strategy_extension_freeze.json',dict(protocol_sha256=sha(OUT/'protocol_strategy_extension.json'),code_sha256=sha(__file__),utc=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime())))
    model=json.loads((OUT/'validation/H04_operator_model.json').read_text());geometry=map_geometry();rows=[]
    dev=pd.read_parquet(OUT/'experiments/H04_operator_calibration.parquet');dev['u_surface_m_s']=dev.error_u;dev['v_surface_m_s']=dev.error_v;dev[['reference_u','reference_v']]=0.
    for hist in ['H06','H07']:
        z=load(OUT/f'experiments/{hist}_source_N60_context.npz');xy,ts,ref=z['xy'],z['times'],z['reference'];nx=len(xy)
        allq=pd.read_parquet(ROOT/f'ceus_v21/experiments/attribution/CEUS_{hist}_O5_common_frozen_v20_input.parquet');allq['source_query_index']=np.arange(len(allq));allq['replay_u'],allq['replay_v']=replay(allq,dev).T
        pools={}
        for name,mask in [('fixed',allq.clip_id.str.contains('_FIXED_')),('mobile',~allq.clip_id.str.contains('_FIXED_'))]:
            a=allq[mask].reset_index(drop=True);pools[name]=a.iloc[np.random.default_rng(23051).permutation(len(a))].reset_index(drop=True)
        designs={};unseen=np.ones(nx,bool)
        for frac in [0.,.5,1.]:
            nm=int(60*frac);q=pd.concat([pools['fixed'].iloc[:60-nm],pools['mobile'].iloc[:nm]],ignore_index=True);H,q=observation_operator(q,xy,ts,geometry);assert len(q)==60
            designs[frac]=(H,q);unseen[np.unique(H.indices%nx)]=False
        native=load(ROOT/f'ceus_v22/experiments/city/transient/{hist}_ref_dx3_dt1_cfl0.9.npz');_,ids=cKDTree(native['xy']).query(xy);ti=np.searchsorted(native['times'],ts);ens={}
        for kind in ['amplitude','delay','roughness']:
            ens[kind]=np.stack([load(ROOT/f'ceus_v22/experiments/city/transient/{hist}_{kind}_m{j}_dx3_dt1_cfl0.9.npz')['values'][ti][:,ids,2:4].astype(float) for j in [0,1,2]])
        ae=np.concatenate(list(ens.values()),axis=0);ens['source']=ae-ae.mean(0)+z['background'][None]
        for frac,(H,q) in designs.items():
            ker=kernels(H,xy,ts,geometry[1],model);R=noise(q,model,True);truth=H@ref.reshape(-1,2)
            ys=dict(image_O5=q[['u_surface_m_s','v_surface_m_s']].to_numpy(),ideal_unbiased=truth,H04_operator_replay=truth+q[['replay_u','replay_v']].to_numpy())
            prefix=f'{hist}_p{frac:g}';q.to_parquet(OUT/f'experiments/strategy_{prefix}_input.parquet',index=False);sparse.save_npz(OUT/f'experiments/strategy_{prefix}_H.npz',H);np.savez_compressed(OUT/f'experiments/strategy_{prefix}_observations.npz',**ys)
            for kind in ['source','amplitude','delay','roughness']:
                c=load(OUT/f'experiments/{hist}_{kind}_N60_context.npz');bg=c['background'];K=ensemble_gains(H,ens[kind],ker,R,model)
                cf=f'experiments/strategy_{hist}_{kind}_context.npz'
                np.savez_compressed(OUT/cf,reference=ref,background=bg,weight_full=c['weight_full'],weight_common_unobserved=c['weight_full']*unseen[None],xy=xy,times=ts)
                for label,y in ys.items():
                    p=apply(K,H,bg,y,[0.,0.] if label=='ideal_unbiased' else model['bias']);pf=f'experiments/strategy_{hist}_{kind}_p{frac:g}_{label}.npz';np.savez_compressed(OUT/pf,prediction=p)
                    for support,w in [('full',c['weight_full']),('common_unobserved',c['weight_full']*unseen[None])]:
                        rows.append(dict(history=hist,background=kind,N=60,mobile_fraction=frac,observation=label,evaluation_support=support,engine='ensemble_operator_H04_R',context_file=cf,prediction_file=pf,n_common_unobserved_nodes=int(unseen.sum()),**metrics(p,ref,bg,w)))
            print('STRATEGY',hist,frac,flush=True)
    pd.DataFrame(rows).to_csv(OUT/'tables/actual_image_strategy_comparison.csv',index=False)

if __name__=='__main__':main()
