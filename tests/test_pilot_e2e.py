import json
import pytest
from scripts.pilot.pipeline import OUT,load_config,ROOT
from scripts.pilot.verify_physical import verify_physical

@pytest.mark.integration
def test_end_to_end_software_acceptance_never_implies_physical_success():
    if not (OUT/"release/manifest.json").exists():pytest.skip("Run the actual pilot before artifact integration tests")
    cfg=load_config(ROOT/'configs/pilot_v01.yaml')
    result=verify_physical(cfg)
    assert result['software_products_verified']
    assert result['physical_validation_passed'] is False
    assert result['allow_full_production'] is False
