"""Raw/filtered/averaged evaluation and support, without rerunning correlations."""
from .common import *
from .numerics import metrics
import warnings

def run():
 folder=OUT/'references/bodart_source_baseline';rows=[]
 for case in ['01_particles','01_mesh']:
  z=np.load(folder/(case+'.npz'));raw=z['prediction'];reference=z['reference'];valid=z['valid'];starts=z['t_start'];ends=z['t_end'];scale=float(z['scale_m_per_pixel'])
  for scope,selection in [('development',starts<2),('held_out_test',starts>=2),('all',np.ones(len(raw),bool))]:
   for level,mask in [('raw',np.isfinite(raw).all(-1)),('filtered_corr085',valid)]:
    m=metrics(raw[selection],reference[selection],mask[selection]);good=mask[selection]&np.isfinite(reference[selection]).all(-1);error=np.linalg.norm(raw[selection]-reference[selection],axis=-1);m.update(case=case,scope=scope,evaluation=level,epe_under_1px=float((error[good]*(ends-starts)[selection,None].repeat(raw.shape[1],axis=1)[good]/scale<1).mean()),mean_time_support_fraction=float(mask[selection].mean()));rows.append(m)
   w=(ends-starts)[selection,None];finite=valid[selection];support=(w*finite).sum(0);fraction=support/w.sum();num=(np.where(finite[...,None],raw[selection],0)*w[...,None]).sum(0);pred=np.divide(num,support[:,None],out=np.full_like(num,np.nan),where=support[:,None]>0);num=(np.where(finite[...,None],reference[selection],0)*w[...,None]).sum(0);ref_common=np.divide(num,support[:,None],out=np.full_like(num,np.nan),where=support[:,None]>0)
   for level,accepted in [('time_mean_author_like_any_support',support>0),('time_mean_pilot_80percent_support',fraction>=.8)]:
    m=metrics(pred,ref_common,accepted);m.update(case=case,scope=scope,evaluation=level,epe_under_1px=float((np.linalg.norm(pred[accepted]-ref_common[accepted],axis=-1)/30/scale<1).mean()) if accepted.any() else None,mean_time_support_fraction=float(fraction.mean()));rows.append(m)
   np.savez_compressed(folder/f'{case}_{scope}_time_mean.npz',prediction=pred,reference_common_support=ref_common,reference_full_time=np.mean(reference[selection],axis=0),support_fraction=fraction,valid_duration_s=support,xy=z['xy'],source_time_scope=scope,not_calibrated_confidence_interval=True)
 table(OUT/'validation/bodart_raw_filtered_time_mean_metrics.csv',rows)

if __name__=='__main__':run()
