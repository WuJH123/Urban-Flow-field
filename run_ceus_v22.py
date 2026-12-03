"""Focused CEUS v2.2 experiment runner, preserving all historical versions."""
from pathlib import Path
import argparse,importlib,json,os,sys,time
os.environ.setdefault('OPENBLAS_NUM_THREADS','1');os.environ.setdefault('OMP_NUM_THREADS','1')
from ceus_v22.src.common import OUT,sha,dump
STAGES=['audit','full-support','identifiability','value','topology','factorial','independent','frontends','paper']
PRODUCTS={'audit':['metadata/history_manifest.csv','metadata/v21_independent_audit.csv','configs/protocol.yaml'],'full-support':['tables/real_experiment_full_support.csv','tables/surface_conversion_robustness.csv'],'identifiability':['tables/shared_bias_identifiability.csv','tables/signal_retention_metrics.csv'],'value':['tables/lab_predictive_observation_value.csv','configs/frozen_value_model.json'],'topology':['tables/hydraulic_topology_stratified_metrics.csv'],'factorial':['tables/predictive_observation_value.csv','tables/mobile_static_factorial_comparison.csv','tables/observation_age_response.csv'],'independent':['tables/final_independent_validation.csv','tables/grid_robustness_paired_metrics.csv'],'frontends':['tables/visual_frontend_comparison.csv','tables/bodart_frontend_comparison.csv'],'paper':['reports/CEUS_v22_final_execution_report_zh.md','manuscript/CEUS_v22_manuscript.md','metadata/figure_contracts.csv']}
SOURCES={'audit':['audit','common'],'full-support':['real_support'],'identifiability':['mechanisms'],'value':['value_core','lab_value'],'topology':['mechanisms'],'factorial':['city_models','city_experiments','value_core','age_control'],'independent':['city_models','city_experiments','value_core'],'frontends':['frontends','frontend_worker'],'paper':['reporting','figures','value_analysis','support_diagnostics']}
def state(stage):
 files=[OUT/'src'/(x+'.py') for x in SOURCES[stage]]+[OUT/'configs/protocol.yaml'];products=[OUT/p for p in PRODUCTS[stage]]
 if any(not p.exists() for p in files+products):return None
 return dict(sources={str(p.relative_to(OUT)):sha(p) for p in files},products={str(p.relative_to(OUT)):sha(p) for p in products},protocol=sha(OUT/'configs/protocol.yaml'))
def checkpoint(stage,adopt=False):
 s=state(stage)
 if s is None:raise RuntimeError('Missing outputs for '+stage)
 dump(OUT/f'metadata/checkpoints/{stage}.json',dict(state=s,execution='actual modules executed individually and independently verified before adoption' if adopt else 'stage runner executed',recorded_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime())))
def valid(stage):
 p=OUT/f'metadata/checkpoints/{stage}.json';return p.exists() and json.loads(p.read_text(encoding='utf8'))['state']==state(stage)
def call(module,fn='run',**kwargs):return getattr(importlib.import_module('ceus_v22.src.'+module),fn)(**kwargs)
def main():
 parser=argparse.ArgumentParser();parser.add_argument('--stage',choices=STAGES+['all'],default='all');parser.add_argument('--resume',action='store_true');parser.add_argument('--offline',action='store_true',help='Use registered local raw sources and cached literature only');parser.add_argument('--verify-only',action='store_true');args=parser.parse_args()
 if args.verify_only:
  report=call('verify');failed=not report['engineering_verified']
  if (OUT/'release/HydroFlow-CEUS-v2.2-research-evidence.zip').exists():failed|=not call('package','verify')['passed']
  return int(failed)
 dirty=False
 for stage in STAGES if args.stage=='all' else [args.stage]:
  if args.resume and not dirty and valid(stage):print('RESUME_VERIFIED',stage,flush=True);continue
  print('EXECUTING',stage,flush=True)
  if stage=='audit':call('audit')
  elif stage=='full-support':call('real_support','models');call('real_support')
  elif stage=='identifiability':call('value_core','calibrate');call('mechanisms','identifiability')
  elif stage=='value':call('lab_value')
  elif stage=='topology':call('mechanisms','topology')
  elif stage=='factorial':call('city_models');call('city_experiments');call('age_control')
  elif stage=='independent':
   if not (OUT/'metadata/final_method_freeze.json').exists():raise RuntimeError('Freeze method and genuinely new final histories before this stage; never silently relabel exposed histories blind')
   call('city_models',independent=True);call('city_experiments',independent=True);call('city_experiments',grid=True);call('value_analysis')
  elif stage=='frontends':call('frontends')
  elif stage=='paper':
   call('support_diagnostics');call('value_analysis');r=call('verify')
   if not r['engineering_verified']:raise RuntimeError('Independent numeric verification failed')
   call('reporting');call('figures')
  checkpoint(stage);dirty=True
 if args.stage in ['all','paper']:
  r=call('verify')
  if not r['engineering_verified']:return 1
  return int(not call('package','build')['passed'])
 return 0
if __name__=='__main__':sys.exit(main())
