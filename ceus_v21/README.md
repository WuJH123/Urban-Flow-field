# HydroFlow-CEUS v2.1

Decision: **MECHANISM_SUPPORTED**, limited mechanism evidence. No universal algorithm superiority or real mobile field precision is certified.

Start with [the executed Chinese report](reports/CEUS_v21_final_execution_report_zh.md), [English manuscript](manuscript/CEUS_v21_manuscript.md) and [scientific gates](reports/scientific_gate_report.json). Negative results and historical v2.0 G6 BLOCKED remain intact.

From the repository root: `.venv-city-v11/Scripts/python.exe run_ceus_v21.py --stage all --offline --resume`. Independent numerical verification: `run_ceus_v21.py --verify-only`. Full regeneration requires the DOI-fixed raw sources and historical inputs in metadata/input_manifest.csv and additional_input_manifest.csv. No raw video is downloaded again.

The local ZIP supports `python readback.py .` in a new extraction directory, using actual included predictions, observations and reference arrays. This recomputes metrics; it does not regenerate raw imagery or certify instrument accuracy. See metadata/data_dictionary.yaml and LICENSE_AND_ATTRIBUTION.md.
