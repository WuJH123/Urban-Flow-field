# HydroFlow-CEUS final mechanism evidence

From project root in PowerShell:

```powershell
.\.venv-city-v11\Scripts\python.exe run_ceus_final.py --stage all --resume
.\.venv-city-v11\Scripts\python.exe run_ceus_final.py --verify-only
.\.venv-city-v11\Scripts\python.exe run_ceus_final.py --stage all --offline --resume
```

For an extracted evidence bundle, install NumPy, pandas and SciPy, then run:

```powershell
python -I ceus_final/src/readback.py .
```

Readback does not run the production estimator or require hidden historical files. Full experiment regeneration in the original workspace requires source data, ANUGA and the frozen historical code. `--resume` reuses only completed stages with matching code/protocol signatures. Newly added diagnostic extensions are identified separately; all H04–H11 are exposed. External imagery is not included or falsely claimed available. No new DOI or formal publication is asserted.
