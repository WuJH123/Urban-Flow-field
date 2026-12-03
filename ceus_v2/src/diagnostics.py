from .common import *

def run():
    metrics=[];risk=[]
    for scene in ['particles','mesh']:
        for layer in ['', '_1s']:
            data={alg:load(ROOT/'pilot_v03/references'/f'bodart_fair_01_{scene}_{alg}{layer}.npz') for alg in ['ncc','openpiv','farneback']}
            shape=data['ncc']['prediction'].shape;common=np.ones(shape[:-1],bool)
            for d in data.values():common&=np.isfinite(d['prediction']).all(-1)&np.isfinite(d['reference']).all(-1)
            for alg,d in data.items():
                valid=np.isfinite(d['prediction']).all(-1)&np.isfinite(d['reference']).all(-1);test=d['test'][:,None];use=valid&test;match=common&test;diff=d['prediction']-d['reference'];epe=np.linalg.norm(diff,axis=-1);speed=np.linalg.norm(d['reference'],axis=-1);estimated=np.linalg.norm(d['prediction'],axis=-1);direction=np.degrees(np.arctan2(diff[...,1]*0+d['prediction'][...,1],d['prediction'][...,0])-np.arctan2(d['reference'][...,1],d['reference'][...,0]));direction=abs((direction+180)%360-180)
                metrics.append(dict(scene=scene,algorithm=alg,layer='1s' if layer else 'frame_pair',historical_regression=True,n=int(use.sum()),common_n=int(match.sum()),own_EPE_m_s=np.mean(epe[use]),common_EPE_m_s=np.mean(epe[match]),coverage=float(use.sum()/max(1,np.broadcast_to(test,valid.shape).sum())),u_MAE_m_s=np.mean(abs(diff[...,0][use])),v_MAE_m_s=np.mean(abs(diff[...,1][use])),speed_bias_m_s=np.mean((estimated-speed)[use]),median_relative_speed_bias_pct=np.median(((estimated-speed)/np.maximum(speed,1e-6))[use])*100,direction_median_deg=np.median(direction[use&(speed>.01)]),reference_relation='historical field_i hypothesis remains unresolved; no new time-index optimization',same_reference_arrays=bool(all(np.allclose(d['reference'],x['reference'],equal_nan=True) for x in data.values()))))
                if not layer:
                    q=d['quality'];order=np.argsort(-q[use]);errors=epe[use][order]
                    for fraction in [.1,.2,.3,.4,.5,.6,.7,.8,.9,1]:
                        n=max(1,int(len(errors)*fraction));risk.append(dict(source='Bodart',scene=scene,algorithm=alg,retention_fraction=fraction,n=n,EPE_m_s=errors[:n].mean(),coverage_of_reference=n/max(1,np.broadcast_to(test,valid.shape).sum()),proxy='source algorithm quality, not probability'))
    table(OUT/'tables/bodart_common_support_metrics.csv',metrics);table(OUT/'tables/risk_coverage.csv',risk)
    d=pd.read_parquet(OUT/'experiments/vision/tweed_survey_holdout_predictions.parquet');rows=[];rng=np.random.default_rng(config()['seed'])
    for key,g in d.groupby(['software','condition']):
        values=[]
        for survey,h in g.groupby('survey'):values.append([np.mean(abs(h.raw_m_s-h.reference_m_s)),np.mean(abs(h.predicted_m_s-h.reference_m_s))])
        a=np.asarray(values);delta=a[:,0]-a[:,1];draw=delta[rng.integers(0,len(delta),(5000,len(delta)))].mean(1);rows.append(dict(software=key[0],condition=key[1],independent_surveys=len(delta),raw_survey_mean_MAE_m_s=a[:,0].mean(),LOSO_survey_mean_MAE_m_s=a[:,1].mean(),paired_MAE_reduction_m_s=delta.mean(),group_bootstrap_p025=np.quantile(draw,.025),group_bootstrap_p975=np.quantile(draw,.975),interpretation='descriptive five-survey uncertainty, no pixel pseudo-replication'))
    table(OUT/'tables/tweed_grouped_statistics.csv',rows)
    new=pd.read_csv(OUT/'tables/new_mobile_image_metrics.csv');table(OUT/'tables/mobile_pose_common_support.csv',new.groupby(['case','path','mode'],as_index=False).agg(clips=('clip_id','nunique'),vectors=('common_n','sum'),clip_mean_common_EPE_m_s=('common_EPE_m_s','mean'),clip_mean_coverage=('coverage','mean')))
    print('DIAGNOSTICS',len(metrics),len(risk),flush=True)
if __name__=='__main__':run()
