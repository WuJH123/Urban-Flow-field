from .common import *
from .production import motion_pair
from .numerics import metrics
import tifffile

def multigap(cfg):
 inventory=pd.read_parquet(OUT/'sources/washtreet/frame_inventory.parquet');rows=[]
 for test in [1,4]:
  files=inventory[inventory.test==test].sort_values('member').path.tolist();left,top,w,h=cfg['washtreet']['rois']['regression']
  for index in [100,500,1000]:
   a=tifffile.imread(ROOT/files[index])[top:top+h,left:left+w];baseline={}
   for gap in [1,2,5,10]:
    b=tifffile.imread(ROOT/files[index+gap])[top:top+h,left:left+w];x,y,motion,diag=motion_pair(a,b)
    for method,(flow,q,fb) in motion.items():
     velocity=flow*.001/(gap/25)
     if gap==1:baseline[method]=velocity
     rows.append(dict(test=test,start_frame=index,end_frame=index+gap,start_s=index/25,gap_frames=gap,method=method,median_speed=float(np.nanmedian(np.linalg.norm(velocity,axis=-1))),median_fb_px=float(np.nanmedian(fb)),multigap_difference_from_adjacent_m_s=float(np.nanmean(np.linalg.norm(velocity-baseline[method],axis=-1))),split='development' if index/25<10 else 'held_out_test',interpretation='observable_pattern_temporal_stability_not_independent_physical_error'))
 table(OUT/'uncertainty/washtreet_multigap_stability.csv',rows)
