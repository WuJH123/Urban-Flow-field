# Visual-to-engineering bridge diagnostic

Matched, retrospective investigation of why actual rendered-image fusion and empirical-error resource simulations gave different benefits. This directory preserves the historical experiments and does not replace their results.

Run from the repository root:

```powershell
.\.venv-city-v11\Scripts\python.exe ceus_final/visual_bridge/run.py
.\.venv-city-v11\Scripts\python.exe ceus_final/visual_bridge/operator_extension.py
.\.venv-city-v11\Scripts\python.exe ceus_final/visual_bridge/strategy_extension.py
.\.venv-city-v11\Scripts\python.exe ceus_final/visual_bridge/negative_controls.py
.\.venv-city-v11\Scripts\python.exe ceus_final/visual_bridge/report.py
.\.venv-city-v11\Scripts\python.exe ceus_final/visual_bridge/plot.py
.\.venv-city-v11\Scripts\python.exe ceus_final/visual_bridge/test_bridge.py
.\.venv-city-v11\Scripts\python.exe ceus_final/visual_bridge/verify.py
```

The actual image measurements were previously estimated from generated images. They are not new real-world flood measurements. The numerical reference is used for evaluation and explicitly labelled oracle/replay diagnostics only.

Protocols 1.1–1.3 are explicitly retrospective additions after the initial matrix, not newly blind tests. The operator calibration uses H04 only. A no-measured-velocity control retains supports and correlation proxies; it isolates velocity innovation, not all information derived from imagery. See `reports/visual_engineering_bridge_report_zh.md` and `tables/claim_evidence_matrix.csv` for supported claims and remaining limits.
