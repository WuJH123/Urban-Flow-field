# HydroFlow-Bench v0.1 candidate pilot

This is a feasibility release, not an accepted scientific benchmark. Read physical_validation.json and data_dictionary.json before use. Direct visual observations, synthetic reference, published radar/SSIV, and interpolated reconstructions have different evidence classes. No dense instrument truth exists here.

Example from project root:
`.venv-pilot/Scripts/python examples/read_pilot.py`

The data subdirectory is independently readable with xarray/Zarr and PyArrow. Candidate-only fields may contain unresolved timing, perspective-plane, water ROI, or global-registration assumptions. Invalid vectors remain NaN. A successful software check is not a physical acceptance claim.
