"""HydroFlow-CEUS v2.1 stage runner. Historical products are read-only."""
from pathlib import Path
import argparse,importlib,json,os,sys,time
os.environ.setdefault('OPENBLAS_NUM_THREADS','1');os.environ.setdefault('OMP_NUM_THREADS','1')
from ceus_v21.src.common import OUT,sha,dump

STAGES=['audit','real-fusion','attribution','gain-response','independent-validation','figures','manuscript']
MODULES={'audit':['audit'],'real-fusion':['liege','bfh','sensitivity'],'attribution':['attribution'],'gain-response':['response','city_response'],'independent-validation':['independent','diagnostics'],'figures':['figures'],'manuscript':['literature','reporting']}
DEPENDENCIES={'audit':['audit.py'],'real-fusion':['liege.py','bfh.py','sensitivity.py','kernels.py'],'attribution':['attribution.py'],'gain-response':['response.py','city_response.py','attribution.py','kernels.py'],'independent-validation':['independent.py','city_response.py','diagnostics.py'],'figures':['figures.py'],'manuscript':['literature.py','reporting.py']}
OUTPUTS={'audit':['metadata/experiment_protocol.yaml','metadata/input_manifest.csv','metadata/historical_result_audit.json'],'real-fusion':['tables/liege_layout_fusion_metrics.csv','tables/bfh_temporal_holdout_metrics.csv','tables/bfh_time_anchor_sensitivity.csv','experiments/liege_fusion/*.npz','experiments/bfh_fusion/*.npz'],'attribution':['tables/observation_error_attribution.csv','tables/objective_term_diagnostics.csv','experiments/attribution/*.npz','experiments/attribution/*.parquet'],'gain-response':['tables/observation_gain_response.csv','tables/city_joint_gain_response.csv','configs/frozen_response_framework.json','experiments/gain_response/*.npz','experiments/gain_response/*.parquet'],'independent-validation':['tables/independent_validation_metrics.csv','tables/independent_image_chain_metrics.csv','validation/independent_grid_same_support.json','experiments/independent_validation/*predictions.npz'],'figures':['figures/Figure_*.png','figures/Figure_*.pdf','figures/Figure_*.svg','metadata/figure_contracts.csv'],'manuscript':['reports/CEUS_v21_final_execution_report_zh.md','reports/scientific_gate_report.json','manuscript/CEUS_v21_manuscript.md','manuscript/references.bib']}

def signature(stage):
 files=[OUT/'src'/n for n in set(DEPENDENCIES[stage]+['common.py'])];files+=[OUT/'metadata/experiment_protocol.yaml',OUT/'metadata/input_manifest.csv'];return {str(p.relative_to(OUT)):sha(p) for p in files if p.exists()}

def outputs(stage):
 result=[]
 for pattern in OUTPUTS[stage]:result+=sorted(OUT.glob(pattern))
 if any(not list(OUT.glob(p)) for p in OUTPUTS[stage]):return None
 return {str(p.relative_to(OUT)):sha(p) for p in set(result) if p.is_file()}

def checkpoint(stage,adopt=False):
 products=outputs(stage)
 if not products:raise RuntimeError('Missing outputs for '+stage)
 dump(OUT/f'metadata/checkpoints/{stage}.json',dict(inputs=signature(stage),outputs=products,execution='adopted prior actual module execution after independent readback' if adopt else 'executed by stage runner',recorded_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime())))

def valid(stage):
 path=OUT/f'metadata/checkpoints/{stage}.json'
 if not path.exists():return False
 j=json.loads(path.read_text(encoding='utf8'));return j['inputs']==signature(stage) and j['outputs']==outputs(stage)

def main():
 p=argparse.ArgumentParser();p.add_argument('--stage',choices=STAGES+['all'],default='all');p.add_argument('--resume',action='store_true');p.add_argument('--offline',action='store_true');p.add_argument('--verify-only',action='store_true');args=p.parse_args()
 if args.verify_only:
  from ceus_v21.src.verify_science import run
  r=run();failed=r['scientific_failed']+r['numeric_readback']['failed']
  if (OUT/'release/HydroFlow-CEUS-v2.1-scientific-candidate.zip').exists():
   from ceus_v21.src.package import verify
   failed+=not verify()['passed']
  return bool(failed)
 dirty=False
 for stage in STAGES if args.stage=='all' else [args.stage]:
  if args.resume and not dirty and valid(stage):print('RESUME_VERIFIED',stage,flush=True);continue
  print('EXECUTING',stage,flush=True)
  for name in MODULES[stage]:
   if name=='reporting':
    from ceus_v21.src.verify_science import run
    r=run()
    if r['scientific_failed'] or r['numeric_readback']['failed']:raise RuntimeError('Independent verification failed')
   module=importlib.import_module('ceus_v21.src.'+name)
   if name=='literature':module.run(offline=args.offline)
   else:module.run()
  checkpoint(stage);dirty=True
 if args.stage in ['all','manuscript']:
  from ceus_v21.src.verify_science import run
  r=run()
  if r['scientific_failed'] or r['numeric_readback']['failed']:return 1
  from ceus_v21.src.package import build
  if not build()['passed']:return 1
 return 0

if __name__=='__main__':sys.exit(main())
