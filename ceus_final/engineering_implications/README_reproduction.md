# Focused engineering implications

The original ceus_final evidence is read-only. New experiment arrays, inputs and metrics are under this module. No large source is redownloaded or replicated. Full execution requires the existing frozen workspace; independent readback requires only included engineering arrays and GIS products.

```powershell
Set-Location "E:\城市流量场重建"
.\.venv-city-v11\Scripts\python.exe run_ceus_engineering.py --stage all --resume
.\.venv-city-v11\Scripts\python.exe run_ceus_engineering.py --verify-only
.\.venv-city-v11\Scripts\python.exe ceus_final/engineering_implications/src/readback.py ceus_final/engineering_implications
```

Stages: audit, allocation, quality-quantity, street-scale, synthesis, manuscript. All scientific results are retrospective controlled evidence, not an online prediction guarantee. Unknown optical area, device/travel costs, field independent-anchor calibration and external mobile imagery remain unknown. The original CEUS scientific acceptance is not upgraded.
