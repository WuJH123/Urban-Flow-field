from run import *

def main():
    dump(OUT/'validation/negative_controls_freeze.json',dict(protocol_sha256=sha(OUT/'protocol_negative_controls.json'),code_sha256=sha(__file__),utc=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime())))
    model=json.loads((OUT/'validation/H04_operator_model.json').read_text());geometry=map_geometry();rows=[]
    for hist in ['H06','H07']:
        z=load(OUT/f'experiments/{hist}_source_N60_context.npz');xy,ts=z['xy'],z['times'];native=load(ROOT/f'ceus_v22/experiments/city/transient/{hist}_ref_dx3_dt1_cfl0.9.npz');_,ids=cKDTree(native['xy']).query(xy);ti=np.searchsorted(native['times'],ts);ens={}
        for kind in ['amplitude','delay','roughness']:
            ens[kind]=np.stack([load(ROOT/f'ceus_v22/experiments/city/transient/{hist}_{kind}_m{j}_dx3_dt1_cfl0.9.npz')['values'][ti][:,ids,2:4].astype(float) for j in [0,1,2]])
        ae=np.concatenate(list(ens.values()),axis=0);ens['source']=ae-ae.mean(0)+z['background'][None]
        designs=[('matched',n,None,f'{hist}_N{n}') for n in [60,120]]+[('strategy',60,f,f'strategy_{hist}_p{f:g}') for f in [0.,.5,1.]]
        for group,N,frac,key in designs:
            H=sparse.load_npz(OUT/f'experiments/{key}_H.npz');q=pd.read_parquet(OUT/f'experiments/{key}_input.parquet');ker=kernels(H,xy,ts,geometry[1],model);R=noise(q,model,True)
            for kind in ['source','amplitude','delay','roughness']:
                cf=f'experiments/{hist}_{kind}_N{N}_context.npz' if group=='matched' else f'experiments/strategy_{hist}_{kind}_context.npz';c=load(OUT/cf);bg=c['background'];ref=c['reference'];K=ensemble_gains(H,ens[kind],ker,R,model)
                actual=q[['u_surface_m_s','v_surface_m_s']].to_numpy();ys=dict(bias_only_no_image=H@bg.reshape(-1,2),image_value_permuted=actual[np.random.default_rng(23051).permutation(len(q))])
                if group=='matched':ys['ideal_unbiased']=H@ref.reshape(-1,2)
                for label,y in ys.items():
                    pred=apply(K,H,bg,y,[0.,0.] if label=='ideal_unbiased' else model['bias']);pf=f'experiments/control_{key}_{kind}_{label}.npz';np.savez_compressed(OUT/pf,prediction=pred)
                    for support in (['full','time_near_10s','unobserved_nodes'] if group=='matched' else ['full','common_unobserved']):
                        rows.append(dict(group=group,history=hist,background=kind,N=N,mobile_fraction=frac,engine='ensemble_operator_H04_R',observation=label,evaluation_support=support,context_file=cf,prediction_file=pf,**metrics(pred,ref,bg,c['weight_'+support])))
            print('CONTROLS',hist,group,N,frac,flush=True)
    pd.DataFrame(rows).to_csv(OUT/'tables/negative_control_metrics.csv',index=False)

if __name__=='__main__':main()
