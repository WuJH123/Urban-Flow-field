"""Post-freeze diagnostic sensitivities; no tuning or independent-test selection."""
from .common import *
from .bfh import data,prediction
from scipy.spatial import cKDTree

def run():
 rows=[];locations=[];cfg=json.loads((OUT/'configs/bfh_frozen_fusion.json').read_text(encoding='utf8'))
 for phi in [0,50,100]:
  for anchor in [-1.,0.,1.]:
   t,l,r,b=data(phi,anchor=anchor);test=(t>=90)&(t<=130);eligible=~((t+1>=90)&(t-1<=130));ids=np.sort(np.r_[*[np.flatnonzero(eligible&(l==j))[::5] for j in [0,1]]])
   for mode in ['CAUSAL','OFFLINE']:
    for method in ['background','time_linear','residual_update','topology_fusion']:
     p,_=prediction(method,t,l,r,b,ids,cfg['temporal_length_s'],.1,mode)
     rows.append(dict(case=f'Phi{phi}_HLSS',anchor_offset_s=anchor,mode=mode,method=method,EPE=abs(p[test]-r[test]).mean(),background_EPE=abs(b[test]-r[test]).mean(),gain=1-abs(p[test]-r[test]).mean()/abs(b[test]-r[test]).mean(),scope='fixed90..130s block;10s revisit;unit alpha; no anchor chosen by test error'))
 table(OUT/'tables/bfh_time_anchor_sensitivity.csv',rows)
 for f in sorted((OUT/'experiments/bfh_fusion').glob('*.npz')):
  z=load(f);test=z['test_mask']
  for j,name in [(0,'PRS'),(1,'PLS')]:
   mask=test&(z['location']==j)
   if not mask.any():continue
   for method in ['background','time_linear','gp','residual_update','topology_fusion']:
    ids=np.flatnonzero(mask);p=z[method];r=z['reference'];locations.append(dict(experiment=f.stem,location=name,method=method,n_test=len(ids),MAE=abs(p[mask]-r[mask]).mean(),peak_speed=p[mask].max(),reference_peak_speed=r[mask].max(),peak_time_s=z['time'][ids[np.argmax(p[mask])]],reference_peak_time_s=z['time'][ids[np.argmax(r[mask])]]))
 table(OUT/'tables/bfh_location_holdout_metrics.csv',locations)
 # Coordinate perturbation is an uncertainty diagnostic, never a registration search.
 rows=[]
 for f in sorted((OUT/'experiments/liege_fusion').glob('*spatial_block_unit.npz')):
  z=load(f);xy=z['xy'];ref=z['reference'];bg=z['background'];tree=cKDTree(xy)
  for dx,dy in [(0,0),(.01,0),(-.01,0),(0,.01),(0,-.01)]:
   dist,ii=tree.query(xy+[dx,dy],k=4);w=1/np.maximum(dist,1e-9)**2;v=np.sum(w[:,:,None]*bg[ii],axis=1)/w.sum(1)[:,None];rows.append(dict(layout=f.name.split('_')[0],offset_x_m=dx,offset_y_m=dy,mean_speed_change_m_s=np.linalg.norm(v-bg,axis=-1).mean(),P95_speed_change_m_s=np.quantile(np.linalg.norm(v-bg,axis=-1),.95),scope='local four-neighbour coordinate sensitivity only; not corrected geometry or independent error budget'))
 table(OUT/'tables/liege_coordinate_sensitivity.csv',rows)
 # Archive old hydraulic h/Q evidence explicitly separate from velocity update claims.
 for name in ['liege_selected_holdout_metrics.csv','bfh_model_metrics.csv']:
  d=pd.read_csv(OLD/'tables'/name);d['provenance']='frozen v2.0 background validation only; no claim of h/Q improvement by velocity updates';table(OUT/'tables'/('background_'+name),d)

if __name__=='__main__':run()
