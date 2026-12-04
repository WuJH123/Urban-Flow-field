"""Finite final mechanism study, with explicit historical read-only reuse."""
import argparse
from ceus_final.src import core
def main():
    p=argparse.ArgumentParser();p.add_argument('--stage',default='all',choices=['audit','mechanism','identifiability','external','independent','figures','manuscript','all']);p.add_argument('--resume',action='store_true');p.add_argument('--offline',action='store_true');p.add_argument('--verify-only',action='store_true');a=p.parse_args();core.init()
    if a.verify_only:
        from ceus_final.src import deliver;deliver.verify();return
    import json
    def fingerprint():
        files=list((core.OUT/'src').glob('*.py'))+[core.ROOT/'run_ceus_final.py',core.OUT/'metadata/final_research_protocol.yaml']
        return {str(p.relative_to(core.ROOT)):core.sha(p) for p in files if p.exists()}
    if a.resume and (core.OUT/'metadata/historical_sha256.json').exists():
        original=json.loads((core.OUT/'metadata/historical_sha256.json').read_text(encoding='utf8'))
        if any(not (core.ROOT/p).exists() or core.sha(core.ROOT/p)!=h for p,h in original.items()):raise RuntimeError('Historical input hash changed; cached stages cannot be reused')
    for s in (['audit','mechanism','identifiability','external','independent','figures','manuscript'] if a.stage=='all' else [a.stage]):
        checkpoint=core.OUT/'metadata'/f'{s}_completed.json'
        if a.resume and checkpoint.exists():
            previous=json.loads(checkpoint.read_text(encoding='utf8'))
            if previous.get('code_protocol_signature')==fingerprint() and all((core.OUT/p).exists() and core.sha(core.OUT/p)==h for p,h in previous.get('output_hashes',{}).items()) and previous.get('output_hashes'):print('RESUME_VERIFIED',s,flush=True);continue
        if s in ['audit','mechanism','identifiability']:getattr(core,s)()
        elif s=='external':
            from ceus_final.src import external;external.run(a.offline)
        elif s=='independent':
            from ceus_final.src import independent;independent.run()
        else:
            from ceus_final.src import deliver;getattr(deliver,s)()
        markers={'audit':['metadata/historical_evidence_audit.json'],'mechanism':['tables/mechanism_decomposition_all_cases.csv','tables/observation_age_alignment.csv'],'identifiability':['tables/identifiability_anchor_experiments.csv'],'external':['tables/external_access_requests.csv'],'independent':['tables/independent_geospatial_validation.csv','tables/grid_robustness_final.csv'],'figures':['figures/figure_contracts_and_captions.csv'],'manuscript':['manuscript/CEUS_FINAL_manuscript_en.md','reports/final_scientific_acceptance.json']}
        core.dump(checkpoint,dict(stage=s,status='EXECUTED',protocol_hash=core.sha(core.OUT/'metadata/final_research_protocol.yaml'),code_protocol_signature=fingerprint(),output_hashes={p:core.sha(core.OUT/p) for p in markers[s]}))
    if a.stage=='all':
        from ceus_final.src import deliver;deliver.verify();deliver.package()
if __name__=='__main__':main()
