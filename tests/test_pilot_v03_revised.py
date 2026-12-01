import numpy as np
import pytest
from scripts.pilot_v03 import revised_temporal as temporal

def test_low_support_observation_is_retained_without_zero_filling():
    v=np.full((25,2,2),np.nan);v[0,0]=[.1,.2]
    r=temporal.statistics(v,.04,1.)
    assert np.allclose(r['mean'][0],[.1,.2])
    assert np.isnan(r['mean'][1]).all()
    assert r['support_fraction'][0]==pytest.approx(.04)
    assert r['max_gap_s'][0]==pytest.approx(.96)
    assert np.isnan(r['effective_sample_size'][0]).all()

def test_effective_samples_do_not_exceed_observed_samples():
    rng=np.random.default_rng(5);v=rng.normal(size=(200,4,2))
    r=temporal.statistics(v,.04,8.)
    assert np.nanmax(r['effective_sample_size'])<=200
    assert np.nanmin(r['effective_sample_size'])>=1
    assert r['support_fraction'].min()==pytest.approx(1.)

def test_long_correlated_sequence_has_lower_effective_n():
    x=np.sin(np.arange(200)/25);v=np.stack([x,x],-1)[:,None,:]
    r=temporal.statistics(v,.04,8.)
    assert (r['effective_sample_size'][0]<40).all()

def test_nonrandom_missingness_remains_unknown_not_zero_bias():
    v=np.ones((25,1,2));v[::2]=np.nan
    r=temporal.statistics(v,.04,1.)
    assert r['missingness_bias_risk'][0]==1
    assert np.isnan(r['total_velocity_uncertainty_m_s']).all()
