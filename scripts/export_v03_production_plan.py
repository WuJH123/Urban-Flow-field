"""Export a forward production plan without changing frozen scientific packages."""
from pathlib import Path
import copy
import hashlib
import json
import yaml

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'pilot_v03'

def export():
    source = OUT / 'revised/reports/formal_production_plan_revised.yaml'
    decision_file = OUT / 'revised/validation/release_reverification.json'
    whitelist = OUT / 'revised/reports/production_whitelist.csv'
    decision = json.loads(decision_file.read_text(encoding='utf8'))
    assert decision['engineering_status'] == 'PASS'
    assert decision['decision'] == 'GO_LIMITED' and decision['production_authorized']
    plan = copy.deepcopy(yaml.safe_load(source.read_text(encoding='utf8')))
    plan['version'] = 'v0.3-revised-operational-export-1'
    plan['authority'] = 'independently verified product whitelist; frozen reports are not overwritten'
    plan['input_sha256'] = {p.relative_to(OUT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                            for p in [source, decision_file, whitelist]}
    plan['source_order'] = ['WASHTREET Test1 W-A conditional V1; Test4 pattern/Q',
                            'Liege BU/P1/A1 conditional V1',
                            'Perks Bradano/Noce conditional V1; Tiber frame-indexed Q',
                            'Bodart fixed orthographic conditional reference; perspective V0']
    for batch in plan.get('source_file_batches', []):
        batch.pop('allowed_scaleup', None)
        batch['authorization_basis'] = 'product whitelist and scope_limitation override inherited historical gate descriptions'
        batch['new_acquisitions_require'] = 'own provenance, time, scale, motion interpretation and reference-support checks; no automatic extrapolation'
        if batch['source'] == 'WASHTREET':
            batch['allowed_scaleup'] = 'Only demonstrated W-A conditions/ROIs: Test1 V1, Test4 Q; human trajectories constrain higher claims, not V1 eligibility'
        if batch['source'] == 'Liege':
            batch['parameters'] = 'IA20; left18/right5/top18/bottom5 px; correlation[0.6,0.98]; source z=0.1 m'
    plan['not_started_full_production'] = True
    target = OUT / 'formal_production_plan_authorized.yaml'
    target.write_text(yaml.safe_dump(plan, allow_unicode=True, sort_keys=False), encoding='utf8')
    print(target)
    return target

if __name__ == '__main__':
    export()
