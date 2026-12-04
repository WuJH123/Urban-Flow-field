"""Focused engineering implications; frozen historical production is never rerun."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1';os.environ['OMP_NUM_THREADS']='1';os.environ['MKL_NUM_THREADS']='1'
import argparse,json
from ceus_final.engineering_implications.src import common as c
def main():
 p=argparse.ArgumentParser();p.add_argument('--stage',default='all',choices=['audit','allocation','quality-quantity','street-scale','synthesis','manuscript','all']);p.add_argument('--resume',action='store_true');p.add_argument('--verify-only',action='store_true');a=p.parse_args();c.init()
 if a.verify_only:
  from ceus_final.engineering_implications.src import reporting;r=reporting.verify();return
 if a.resume and (c.OUT/'metadata/historical_sha256.json').exists():
  protected=json.loads((c.OUT/'metadata/historical_sha256.json').read_text(encoding='utf8'));changed=[f for f,h in protected.items() if not (c.ROOT/f).exists() or c.sha(c.ROOT/f)!=h]
  if changed:raise RuntimeError('Frozen historical input changed; cached analysis cannot be reused')
 for stage in (['audit','allocation','quality-quantity','street-scale','synthesis','manuscript'] if a.stage=='all' else [a.stage]):
  marker=c.OUT/'metadata'/f'{stage}_completed.json';signature={str(x.relative_to(c.ROOT)):c.sha(x) for x in [*c.OUT.joinpath('src').glob('*.py'),c.ROOT/'run_ceus_engineering.py']}
  if a.resume and marker.exists():
   old=json.loads(marker.read_text(encoding='utf8'))
   if old.get('signature')==signature and old.get('protocol_sha256')==c.sha(c.OUT/'configs/engineering_experiment_design.yaml') and all((c.OUT/f).exists() and c.sha(c.OUT/f)==h for f,h in old.get('outputs',{}).items()) and old.get('outputs'):print('RESUME',stage,flush=True);continue
  if stage=='audit':c.audit()
  elif stage in ['allocation','quality-quantity']:
   from ceus_final.engineering_implications.src import experiments;getattr(experiments,'allocation' if stage=='allocation' else 'quality_quantity')()
  elif stage=='street-scale':
   from ceus_final.engineering_implications.src import streets;streets.run()
  else:
   from ceus_final.engineering_implications.src import reporting;getattr(reporting,stage)()
  markers={'audit':['metadata/reusable_assets.csv'],'allocation':['tables/mixed_sensing_all_results.csv'],'quality-quantity':['tables/quality_quantity_response.csv','tables/independent_anchor_reconstruction.csv','tables/real_experiment_resource_sensitivity.csv'],'street-scale':['tables/street_segment_reconstruction_metrics.csv'],'synthesis':['tables/engineering_configuration_comparison.csv','tables/grouped_configuration_evaluation.csv'],'manuscript':['manuscript/CEUS_engineering_manuscript_en.md','manuscript/CEUS_engineering_manuscript_zh.md']};files=set(markers[stage])
  import pandas as pd
  for f in list(files):
   if f.endswith('.csv'):
    d=pd.read_csv(c.OUT/f)
    for col in ['prediction_file','input_file','context_file','support_file']:
     if col in d:files.update(d[col].dropna().unique())
  if stage=='street-scale':files.update(str(p.relative_to(c.OUT)) for p in (c.OUT/'maps').glob('*.gpkg'))
  c.dump(marker,dict(signature=signature,protocol_sha256=c.sha(c.OUT/'configs/engineering_experiment_design.yaml'),outputs={f:c.sha(c.OUT/f) for f in sorted(files)}))
 if a.stage=='all':
  from ceus_final.engineering_implications.src import reporting;reporting.verify();reporting.package()
if __name__=='__main__':main()
