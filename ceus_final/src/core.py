"""Final finite mechanism study. Historical inputs are read-only."""
from pathlib import Path
import numpy as np
import pandas as pd
import json, hashlib, datetime, subprocess, sys, shutil
from scipy.linalg import null_space
from scipy.stats import spearmanr

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'ceus_final'
OLD=ROOT/'ceus_v22'

def init():
    for s in ['metadata','tables','reports','experiments','validation','logs','manuscript','figures','release','sources','configs']:(OUT/s).mkdir(parents=True,exist_ok=True)
def sha(p):
    h=hashlib.sha256()
    with open(p,'rb') as f:
        for b in iter(lambda:f.read(2**20),b''):h.update(b)
    return h.hexdigest()
def dump(p,x):
    p=Path(p);p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(x,ensure_ascii=False,indent=2,default=lambda x:x.item() if hasattr(x,'item') else str(x)),encoding='utf8')
def tab(name,rows):pd.DataFrame(rows).to_csv(OUT/'tables'/f'{name}.csv',index=False)
def load(p):
    with np.load(p,allow_pickle=False) as z:return {k:z[k] for k in z.files}
def save(name,**z):
    p=OUT/'experiments'/f'{name}.npz';p.parent.mkdir(parents=True,exist_ok=True);np.savez_compressed(p,**z);return str(p.relative_to(OUT))

def audit():
    init();protocol=OUT/'metadata/final_research_protocol.yaml'
    if not protocol.exists():
        import yaml
        p=dict(version='CEUS-v23-FINAL',frozen_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),base_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),hypotheses=['Matched support age effects depend on historical versus current background residual alignment','Matched acquisition budget does not establish universal mobile superiority','Same-source repetitions leave common state-bias null modes; independent constraints must project onto these modes'],exposed='All H04-H11 and existing physical experiments',independent=dict(geometry='Controlled independent street network, not second real city if public geographic retrieval fails',holes=[[[20,12],[34,12],[34,25],[20,25]],[[44,30],[58,30],[58,46],[44,46]],[[16,39],[29,39],[29,50],[16,50]]],domain_m=[80,60],bed='100 - .003*x + .0005*y',processes=['J01 broad pulse: .03+.26 triangular(center65,width45)','J02 double pulse: .03+.18 triangular(45,25)+.28 triangular(125,30)'],backgrounds=['amplitude .8','roughness .05 versus reference .03'],dx_m=3,output_dt_s=1,finaltime_s=180,seed=2304,strategies=['fixed','moving'],quality=['ideal','H04 empirical block'],budget='equal retained observations after geometry/background screening; up to60',evaluation='frozen coarse background-derived supports; area*time weighted; offline reconstruction',image_chain='single preselected J01 t65, translating orthographic camera, NCC'),anchors=dict(seed=2302,noise_s_m_s=[.001,.01,.05,.1],repetitions=[1,4,16],scalar_anchor='one component only',two_component='independent vector anchor',interpretation='controlled numerical capacity only; not real instrument'),statistics='paired effects within process; layouts/processes/geography are units, no pixel p-values',no_new_predictor=True,no_new_human_annotation=True)
        protocol.write_text(yaml.safe_dump(p,allow_unicode=True,sort_keys=False),encoding='utf8')
    manifest=OUT/'metadata/historical_sha256.json'
    if not manifest.exists():
        files=[p for r in ['ceus_v2','ceus_v21','ceus_v22'] for p in (ROOT/r).rglob('*') if p.is_file() and not any(q in p.parts for q in ['release','logs','__pycache__','checkpoints']) and p.suffix not in ['.pyc','.msh']]
        dump(manifest,{str(p.relative_to(ROOT)):sha(p) for p in files})
    # Independent verifier executes against a temporary mirror; historical reports stay immutable.
    mirror=OUT/'validation/historical_readback';mirror.mkdir(parents=True,exist_ok=True)
    for name in ['experiments','tables','references']:
        dst=mirror/name
        if not dst.exists():
            r=subprocess.run(['cmd','/c','mklink','/J',str(dst),str(OLD/name)],capture_output=True,text=True)
            if r.returncode:raise RuntimeError(r.stdout+r.stderr)
    r=subprocess.run([sys.executable,str(OLD/'src/readback.py'),str(mirror)],capture_output=True,text=True)
    (OUT/'logs/historical_readback.log').write_text(r.stdout+r.stderr,encoding='utf8')
    if r.returncode:raise RuntimeError('Historical independent readback failed')
    dump(OUT/'metadata/historical_evidence_audit.json',dict(original_result_verifier='v2.2 standalone implementation, isolated output directory',result=json.loads((mirror/'validation/numeric_readback.json').read_text()),historical_files=len(json.loads(manifest.read_text(encoding='utf8'))),protocol_sha256=sha(protocol)))

def decomposition(background,reference,prediction,weights,vector=True):
    b=np.asarray(background,dtype=float);r=np.asarray(reference,dtype=float)-b;d=np.asarray(prediction,dtype=float)-b;w=np.asarray(weights,float)
    if not vector:r=r[...,None];d=d[...,None]
    good=(w>0)&np.isfinite(w)&np.isfinite(r).all(-1)&np.isfinite(d).all(-1)
    if not good.any():return dict(status='EMPTY_SUPPORT')
    w=w[good];w=w/w.sum();r=r[good];d=d[good]
    R=np.sum(w*np.sum(r*r,-1));D=np.sum(w*np.sum(d*d,-1));C=np.sum(w*np.sum(r*d,-1));F=np.sum(w*np.sum((r-d)**2,-1))
    be=np.sum(w*np.linalg.norm(r,axis=-1));pe=np.sum(w*np.linalg.norm(r-d,axis=-1));den=np.sqrt(R*D)
    return dict(status='EVALUATED',n_support=int(good.sum()),background_squared_norm_m2_s2=R,update_squared_norm_m2_s2=D,alignment_dot_m2_s2=C,fused_squared_norm_m2_s2=F,absolute_squared_gain_m2_s2=R-F,G_MSE=1-F/R if R>0 else np.nan,q=np.sqrt(D/R) if R>0 else np.nan,alignment=C/den if den>0 else np.nan,identity_residual=(R-F)-(2*C-D),background_EPE=be,EPE=pe,EPE_gain=1-pe/be if be>0 else np.nan,scope='reference-dependent post-evaluation diagnostic; squared vector norm, not component MSE')

def mechanism():
    init();rows=[];cache={}
    names=['predictive_observation_value','lab_predictive_observation_value','final_independent_validation','grid_value_metrics','observation_age_response','liege_full_support','bfh_full_support']
    for name in names:
        d=pd.read_csv(OLD/'tables'/f'{name}.csv')
        for rr in d.to_dict('records'):
            f=rr['array_file'];z=cache.get(f)
            if z is None:z=load(OLD/f);cache[f]=z
            method=rr['method'];vector=z['reference'].ndim>1 and z['reference'].shape[-1]==2
            w=z.get('weights',z.get('area',np.ones_like(z['reference'])))
            if name=='liege_full_support':w=z['area']*z['test_mask']
            if name=='bfh_full_support':
                t=z['time'];loc=z['location']==rr['location'];peak=t[np.flatnonzero(loc)[np.argmax(z['reference'][loc])]];stage=rr['stage'];w=loc&(np.ones(len(t),bool) if stage=='full' else t<peak-10 if stage=='rising' else abs(t-peak)<=10 if stage=='peak' else t>peak+10)
            metrics=decomposition(z['background'],z['reference'],z[method],w,vector)
            meta={k:v for k,v in rr.items() if k not in metrics};meta.update(source=name,array_file=str((OLD/f).relative_to(ROOT)),**metrics)
            if 'obs_y' in z:
                from ceus_v22.src.value_core import integrated_sample
                ts=z.get('times',z.get('logical_support'))
                if ts is not None:
                    ids=z['obs_nodes'].astype(int);ob=integrated_sample(z['background'],ts,z['obs_start'],z['obs_end'],ids);oref=integrated_sample(z['reference'],ts,z['obs_start'],z['obs_end'],ids)
                    meta.update(observation_EPE=np.linalg.norm(z['obs_y']-oref,axis=-1).mean(),background_at_observation_EPE=np.linalg.norm(ob-oref,axis=-1).mean(),innovation_RMS=np.sqrt(np.mean((z['obs_y']-ob)**2)),spatial_coverage=len(np.unique(ids))/z['background'].shape[1])
            rows.append(meta)
        cache.clear();print('MECHANISM',name,len(d),flush=True)
    attribution=pd.read_csv(ROOT/'ceus_v21/tables/observation_error_attribution.csv')
    for rr in attribution.to_dict('records'):
        key=f'{rr["case"]}_{rr["tier"]}_{rr["support"]}_{rr["treatment"]}'
        p=ROOT/'ceus_v21/experiments/attribution'/f'{key}.npz'
        if not p.exists():continue
        z=load(ROOT/'ceus_v21/experiments/attribution'/f'{rr["case"]}_target.npz');pr=load(p)['prediction'];w=z['weight']*z['wet'];rows.append(dict(source='O0_O5_and_interaction_arrays',history=rr['case'],method=rr['treatment'],tier=rr['tier'],support=rr['support'],array_file=str(p.relative_to(ROOT)),**decomposition(z['background'],z['reference'],pr,w)))
    dd=pd.DataFrame(rows);tab('mechanism_decomposition_all_cases',rows);tab('update_alignment_amplitude',dd.to_dict('records'))
    # Existing O0-O5 ablation has explicit support/treatment, never additive causal components.
    q=pd.read_csv(ROOT/'ceus_v21/tables/observation_error_attribution.csv');q['interpretation']='ordered replacement with interactions, not additive independent error';tab('visual_information_loss_summary',q.to_dict('records'))
    structure=[]
    for name in ['predictive_observation_value','final_independent_validation']:
        d=pd.read_csv(OLD/'tables'/f'{name}.csv').drop_duplicates(['history','kind'])
        for rr in d.to_dict('records'):
            z=load(OLD/rr['array_file']);r=z['reference']-z['background'];w=z['weights'];mean=np.sum(r*w[...,None],axis=(0,1))/w.sum();sp=np.mean(r,axis=0);tm=np.mean(r,axis=1)
            def corr(a,b):
                a=a.reshape(-1);b=b.reshape(-1)
                return float(np.corrcoef(a,b)[0,1]) if np.std(a)>0 and np.std(b)>0 else np.nan
            from scipy.spatial.distance import cdist
            dist=cdist(z['xy'],z['xy']);pairs=(dist>0)&(dist<8);sim=(sp@sp.T)/np.maximum(np.linalg.norm(sp,axis=1)[:,None]*np.linalg.norm(sp,axis=1)[None],1e-12)
            structure.append(dict(history=rr['history'],kind=rr['kind'],systematic_u=mean[0],systematic_v=mean[1],lag2s_component_correlation=corr(tm[:-1],tm[1:]),near8m_residual_cosine=np.mean(sim[pairs]),background_RMS=np.sqrt(np.sum(w*np.sum(r*r,-1))/w.sum()),correlation_scope='fixed lag and distance bin, proxies not fitted correlation lengths'))
    tab('background_error_structure',structure)
    # Controlled age intervention: identical positions/count/quality, compare source residual with current need.
    age=[]
    for rr in pd.read_csv(OLD/'tables/observation_age_response.csv').to_dict('records'):
        z=load(OLD/rr['array_file']);h=load(OLD/f'experiments/city/transient/{rr["history"]}_roughness_m0_dx3_dt1_cfl0.9.npz')
        from ceus_v22.src.city_experiments import context,field_at
        if rr['method']!='V1':continue
        xy,ts,bg,ens,w,dom=context(rr['history'],'roughness');ref=field_at(load(OLD/f'experiments/city/transient/{rr["history"]}_ref_dx3_dt1_cfl0.9.npz'),xy,ts,dom)[:,:,2:4]
        from ceus_v22.src.value_core import integrated_sample
        source=z['obs_y']-integrated_sample(bg[:,:,2:4],ts,z['obs_start'],z['obs_end'],z['obs_nodes']);need=z['reference'][-1,z['obs_nodes']]-z['background'][-1,z['obs_nodes']];den=np.linalg.norm(source)*np.linalg.norm(need)
        match=np.sum(source*need)/den if den else np.nan
        for method in ['V1','V2']:age.append(dict(**{k:rr[k] for k in ['history','strategy','target_time_s','age_s','n_observations']},method=method,historical_current_residual_cosine=match,source_residual_RMS=np.sqrt(np.mean(source**2)),current_needed_RMS=np.sqrt(np.mean(need**2)),source_to_current_norm_ratio=np.linalg.norm(source)/np.linalg.norm(need) if np.linalg.norm(need)>0 else np.nan,**decomposition(z['background'],z['reference'],z[method],z['weights']),array_file=str((OLD/rr['array_file']).relative_to(ROOT))))
    tab('observation_age_alignment',age)
    summaries=[]
    for source,scope,excluded in [('predictive_observation_value','exposed_city',[]),('final_independent_validation','frozen_independent',[]),('lab_predictive_observation_value','real_lab',[]),('lab_predictive_observation_value','real_lab_fusion_holdout',['CO']),('lab_predictive_observation_value','real_lab_holdout_noCE',['CO','CE'])]:
        q=dd[(dd.source==source)&~dd.history.isin(excluded)]
        for method,g in q.groupby('method'):
            x=g.predicted_value_m2_s2.to_numpy();y=g.absolute_squared_gain_m2_s2.to_numpy()/2;positive=y>0;accepted=x>0;sensitivity=np.mean(accepted[positive]) if positive.any() else np.nan;specificity=np.mean(~accepted[~positive]) if (~positive).any() else np.nan
            summaries.append(dict(scope=scope,method=method,n_designs=len(g),independent_groups=g.history.nunique(),rank_correlation=spearmanr(x,y).statistic,negative_case_specificity=specificity,balanced_sign_accuracy=(sensitivity+specificity)/2,sign_accuracy=np.mean(accepted==positive),actual_positive_fraction=positive.mean(),use_fraction=accepted.mean(),false_accept_fraction=np.mean(~positive[accepted]) if accepted.any() else np.nan,prediction_MAE_m2_s2=np.mean(abs(x-y)),reference='actual re-read array-derived component MSE, not copied report'))
    tab('predictive_transfer_failure',summaries)
    tab('common_engine_selection',pd.read_csv(OLD/'tables/common_engine_selection_ablation.csv').to_dict('records'))
    tab('mobile_static_tradeoffs_full',pd.read_csv(OLD/'tables/paired_mobile_static_effects.csv').to_dict('records'))
    tab('hydraulic_topology_mechanisms',pd.read_csv(OLD/'tables/hydraulic_topology_stratified_metrics.csv').to_dict('records'))
    print('DECOMPOSITIONS',len(dd),'max identity',dd.identity_residual.abs().max(),flush=True)

def identifiability():
    init();rows=[];sing=[];rng=np.random.default_rng(2302)
    original=load(OLD/'experiments/mechanism/D_multi_clip_joint.npz');state=original['reference_state_increment'];bias=original['reference_shared_bias'];n=len(state);g=len(bias)
    # Both Cartesian components explicitly represented: common offset null-space dimension two.
    for repetitions in [1,4,16]:
        H=np.tile(np.eye(n),(g*repetitions,1));Z=np.tile(np.repeat(np.eye(g),n,axis=0),(repetitions,1));base=np.kron(np.c_[H,Z],np.eye(2));truth=np.r_[state.ravel(),bias.ravel()];y=base@truth+rng.normal(0,.01,len(base));N=null_space(base);p=base.shape[1]
        anchor=np.zeros((2,p));anchor[0,0]=1;anchor[1,1]=1
        ba=np.zeros((2,p));ba[0,2*n]=1;ba[1,2*n+1]=1
        parallel=np.repeat(anchor[:1],2,axis=0);oblique=np.array([[1,1],[-1,1]])/np.sqrt(2)@anchor
        for kind,A in [('none',np.zeros((0,p))),('single_scalar',anchor[:1]),('parallel_direction',parallel),('independent_velocity_vector',anchor),('independent_bias_vector',ba),('two_nonparallel_directions',oblique),('zero_mean_regularizer',np.c_[np.zeros((2,2*n)),np.tile(np.eye(2),(1,g))/g])]:
            rank0=np.linalg.matrix_rank(base);rank=np.linalg.matrix_rank(np.r_[base,A]);anorm=np.linalg.norm(A@N) if len(A) else 0
            for sigma in ([.01] if kind in ['none','zero_mean_regularizer'] else [.001,.01,.05,.1]):
                measured=A@truth+rng.normal(0,sigma,len(A)) if kind!='zero_mean_regularizer' else np.zeros(len(A));D=np.r_[base/.01,A/sigma];d=np.r_[y/.01,measured/sigma];sol=np.linalg.lstsq(D,d,rcond=None)[0];s=np.linalg.svd(D,compute_uv=False);ranktol=[np.linalg.matrix_rank(D,tol=s[0]*t) for t in [1e-12,1e-10,1e-8]];est=sol[:2*n].reshape(n,2);eb=sol[2*n:].reshape(g,2);pred=H@est+Z@eb
                file=save(f'anchors/r{repetitions}_{kind}_s{sigma:g}',design=base,anchor=A,truth=truth,observation=y,anchor_observation=measured,solution=sol,weighted_design=D,weighted_observation=d,null_space=N,state_reference=state,bias_reference=bias,noise_std=np.array([.01,sigma]))
                rows.append(dict(repetitions=repetitions,n_visual=len(base),anchor=kind,anchor_sigma_m_s=sigma,parameters=p,rank_without_anchor=rank0,rank_with_anchor=rank,nullity_without=p-rank0,nullity_after=p-rank,anchor_null_projection=anorm,condition_number=s[0]/s[-1] if rank==p else np.inf,state_RMSE=np.sqrt(np.mean((est-state)**2)),bias_RMSE=np.sqrt(np.mean((eb-bias)**2)),signal_retention=np.sum(est*state)/np.sum(state**2),shared_bias_leakage_mean=np.linalg.norm(np.mean(est-state,axis=0)),fit_RMSE=np.sqrt(np.mean((pred-(H@state+Z@bias))**2)),physical_independence=kind not in ['none','zero_mean_regularizer'],rank_tolerance_stable=len(set(ranktol))==1,array_file=file,evidence='controlled numerical anchors, not real field instruments',standardization='all unknowns are velocity increments in m/s; same physical parameter scale, noise-whitened rows'))
                if sigma==.01:
                    sing.extend(dict(repetitions=repetitions,anchor=kind,index=i,singular_value=v) for i,v in enumerate(s))
                if repetitions==4:
                    # Prespecified conditional-noise capacity audit, not calibrated real-domain uncertainty.
                    draws=32;Ym=(base@truth)[:,None]+rng.normal(0,.01,(len(base),draws));Am=(A@truth)[:,None]+rng.normal(0,sigma,(len(A),draws)) if kind!='zero_mean_regularizer' else np.zeros((len(A),draws));sols=np.linalg.lstsq(D,np.r_[Ym/.01,Am/sigma],rcond=None)[0];err=np.sqrt(np.mean((sols[:2*n]-truth[:2*n,None])**2,axis=0));berr=np.sqrt(np.mean((sols[2*n:]-truth[2*n:,None])**2,axis=0));mcfile=save(f'anchor_mc/{kind}_s{sigma:g}',design=D,observations=np.r_[Ym/.01,Am/sigma],solutions=sols,truth=truth,state_RMSE=err,bias_RMSE=berr)
                    rows[-1].update(noise_replicates=draws,state_RMSE_noise_mean=err.mean(),state_RMSE_noise_p10=np.quantile(err,.1),state_RMSE_noise_p90=np.quantile(err,.9),bias_RMSE_noise_mean=berr.mean(),noise_array_file=mcfile)
        print('ANCHORS',repetitions,flush=True)
    tab('identifiability_anchor_experiments',rows);tab('anchor_uncertainty_sensitivity',rows);tab('state_bias_recovery_metrics',rows);tab('design_matrix_singular_values',sing)
