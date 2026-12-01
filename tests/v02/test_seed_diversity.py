import numpy as np
from scripts.pilot_v02.sparse import frozen_mask

def test_seed_changes_frozen_block_gap_and_trajectory():
 x,y=np.meshgrid(np.arange(8.),np.arange(5.));xy=np.c_[x.ravel(),y.ravel()]
 for task in ['spatial_block','temporal_gap','moving_fov']:
  masks=[frozen_mask(xy,30,.5,task,s) for s in range(11,16)]
  assert len({m.tobytes() for m in masks})>=3
