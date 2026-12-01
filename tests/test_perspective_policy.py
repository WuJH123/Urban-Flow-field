import pytest
from scripts.pilot.pipeline import OUT

def test_unidentified_perspective_is_not_a_metric_observation_product():
 if not (OUT/"validation/pilot_metrics.csv").exists():pytest.skip("Run real pilot first")
 assert not (OUT/'velocity_fields/02_cloudy').exists()
 assert (OUT/'diagnostics/perspective_plane_z0/02_cloudy/openpiv/pairs.zarr').exists()
