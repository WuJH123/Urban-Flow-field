"""Fail closed on missing sources, corrupt downloads or incomplete decoding."""
import csv
import json
from pathlib import Path
import numpy as np
import cv2
from download import ROOT, RECORDS, digest
from process import save

def main():
    checks = []
    timing = []
    for name, rid in RECORDS.items():
        metadata = json.loads((ROOT/'data/metadata'/f'{rid}.json').read_text(encoding='utf-8'))
        for item in metadata['files']:
            p = ROOT/'data/raw'/name/item['key']
            alg, expected = item['checksum'].split(':')
            ok = p.exists() and p.stat().st_size == item['size'] and digest(p, alg) == expected
            checks.append({'check': str(p.relative_to(ROOT)), 'ok': ok})
    catalog = json.loads((ROOT/'outputs/catalog.json').read_text(encoding='utf-8'))
    checks.append({'check':'nine_leitao_videos', 'ok':sum('data/raw/leitao/' in s['source'] for s in catalog) == 9})
    for s in catalog:
        checks.append({'check':s['sequence_id'] + '_decoded_nonempty', 'ok':s['decoded_frames'] > 0})
        with (ROOT/'outputs/sequences'/s['sequence_id']/'frames.csv').open(encoding='utf-8') as f:
            rows = list(csv.DictReader(f))
        times = np.array([float(r['decoder_time_s']) for r in rows if r['decoder_time_s']])
        timing.append(dict(sequence_id=s['sequence_id'], missing=len(rows)-len(times), gaps=int(np.sum(np.diff(times)>1.5/s['fps'])), nonincreasing=int(np.sum(np.diff(times)<=0))))
        checks.append({'check':s['sequence_id'] + '_timeline', 'ok': len(rows) == s['decoded_frames'] and all(int(r['frame_index']) == i and abs(float(r['nominal_time_s']) - i/s['fps']) < 1e-7 for i,r in enumerate(rows))})
        samples = [ROOT/'outputs/sequences'/s['sequence_id']/r['sample_path'] for r in rows if r['sample_path']]
        checks.append({'check':s['sequence_id'] + '_samples_exist', 'ok':bool(samples) and all(p.exists() and p.stat().st_size > 0 for p in samples)})
        if samples and samples[0].exists():
            image = cv2.imdecode(np.fromfile(samples[0], dtype=np.uint8), cv2.IMREAD_COLOR)
            checks.append({'check':s['sequence_id'] + '_sample_native_resolution', 'ok':image is not None and image.shape[:2] == (s['height'],s['width'])})
    z = np.load(ROOT/'outputs/references/bodart_world_vectors.npz', allow_pickle=False)
    velocity = z['velocity_m_s']
    xy = z['xy_m']
    checks.append({'check':'bodart_reference_shape', 'ok': z['velocity_m_s'].shape == (len(z['source_index']), len(z['xy_m']), 2)})
    refmeta = json.loads((ROOT/'outputs/references/bodart_world_vectors.json').read_text(encoding='utf-8'))
    exact = True
    for i, source in enumerate(refmeta['sources']):
        original = np.loadtxt(ROOT/source, skiprows=1)
        exact = exact and np.array_equal(original[:, :2],xy,equal_nan=True) and np.array_equal(original[:, 2:4],velocity[i],equal_nan=True)
    checks.append({'check':'bodart_source_values_preserved', 'ok':bool(exact)})
    for p in sorted((ROOT/'data/raw/leitao').glob('*.txt')):
        with p.open(encoding='utf-8-sig') as f:
            original = list(csv.DictReader(f))
        with (ROOT/'outputs/references'/f'{p.stem}.csv').open(encoding='utf-8') as f:
            converted = list(csv.DictReader(f))
        ok = len(original) == len(converted)
        for a,b in zip(original,converted):
            for src,dst,scale in [('t_s','time_s',1),('RefWD_mm','water_depth_m',.001),('RefV_m/s','bulk_velocity_m_s',1),('SSIVV_m/s','published_ssiv_m_s',1)]:
                val = (a.get(src) or '').strip()
                ok = ok and (not b[dst] if not val else np.isclose(float(val)*scale,float(b[dst]),equal_nan=True))
        checks.append({'check':p.stem+'_reference_conversion', 'ok':bool(ok)})
    report = dict(passed=all(c['ok'] for c in checks), checks=checks, videos=len(catalog), frames=sum(s['decoded_frames'] for s in catalog), frame_count_anomalies=[s['sequence_id'] for s in catalog if not s['decode_count_matches']], timing_diagnostics=timing, physical_validation_passed=False)
    save(ROOT/'outputs/verification.json', report)
    print(json.dumps({k:v for k,v in report.items() if k != 'checks'}, indent=2))
    if not report['passed']:
        raise SystemExit('Verification failed: ' + str([c for c in checks if not c['ok']]))

if __name__ == '__main__':
    main()
