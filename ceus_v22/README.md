# HydroFlow-CEUS v2.2 — focused final research strengthening

Scientific decision: **PREDICTIVE_CORE_NOT_SUPPORTED**. This is a research experiment bundle, not a new dataset version or certified deployment product. The no-truth predictor is executable, but reliable observation acceptance and rejection are not established. Negative results and earlier versions remain intact.

See reports/CEUS_v22_final_execution_report_zh.md, reports/scientific_gate_report.json and manuscript/CEUS_v22_manuscript.md. Numeric readback from the repository: `.venv-city-v11/Scripts/python.exe run_ceus_v22.py --verify-only`. Complete raw reruns require frozen historical inputs, both existing Python environments and DOI-referenced sources. Isolated package readback needs numpy, pandas and scipy: `python readback.py .`.

Prediction is conditional on acquired observations and known quality metadata, before assimilation; it does not forecast unknown future image quality, certify vehicle accessibility or use test truth. Main reconstructions are offline; the age-only control and BFH causal modes are labelled separately. See metadata/measurement_support_scope.json.
