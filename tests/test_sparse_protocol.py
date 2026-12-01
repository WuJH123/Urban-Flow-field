import numpy as np
from scripts.pilot.experiments import fixed_count_mask

def test_retention_is_exact_to_nearest_point_not_bernoulli_expectation():
 rng=np.random.default_rng(20261201)
 mask=fixed_count_mask(221,.2,rng)
 assert mask.dtype==bool
 assert mask.sum()==44
