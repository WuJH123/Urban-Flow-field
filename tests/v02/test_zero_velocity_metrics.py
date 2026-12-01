import numpy as np
from scripts.pilot_v02.numerics import metrics

def test_zero_reference_has_absolute_but_no_relative_direction_error():
 m=metrics(np.zeros((3,2)),np.zeros((3,2)))
 assert m['epe']==0
 assert m['median_rme_percent'] is None
 assert m['direction_error_deg'] is None
