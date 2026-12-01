"""Pinned Zenodo acquisition with resumable transfers and mandatory checksums."""
import argparse
import concurrent.futures
import hashlib
import json
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RECORDS = {'leitao': '1256007', 'bodart': '6956608'}

def digest(path, algorithm='md5'):
    h = hashlib.new(algorithm)
    with path.open('rb') as f:
        for b in iter(lambda: f.read(4 * 1024 * 1024), b''):
            h.update(b)
    return h.hexdigest()

def acquire(item, folder):
    target = folder / item['key']
    algorithm, expected = item['checksum'].split(':')
    if target.exists() and target.stat().st_size == item['size'] and digest(target, algorithm) == expected:
        return target
    partial = target.with_name(target.name + '.part')
    for attempt in range(6):
        try:
            offset = partial.stat().st_size if partial.exists() else 0
            if offset > item['size']:
                partial.unlink(); offset = 0
            if offset < item['size']:
                url = item['links']['self']
                # Public file endpoint avoids long buffering seen on API content responses.
                if '/api/records/' in url:
                    url = url.replace('/api/records/', '/records/').removesuffix('/content') + '?download=1'
                req = urllib.request.Request(url, headers={'Range': f'bytes={offset}-'} if offset else {})
                with urllib.request.urlopen(req, timeout=90) as response:
                    append = offset and response.status == 206
                    if append and not response.headers.get('Content-Range', '').startswith(f'bytes {offset}-'):
                        raise ValueError('Invalid Content-Range')
                    with partial.open('ab' if append else 'wb') as out:
                        for block in iter(lambda: response.read(1024 * 1024), b''):
                            out.write(block)
            if partial.stat().st_size != item['size'] or digest(partial, algorithm) != expected:
                partial.unlink()
                raise ValueError('Size/checksum mismatch: ' + target.name)
            partial.replace(target)
            print('VERIFIED', target.name, item['size'], flush=True)
            return target
        except Exception as error:
            print('Retry', attempt + 1, target.name, str(error), flush=True)
            if attempt == 5:
                raise
            time.sleep(min(2 ** attempt, 30))

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--dataset', choices=['all', *RECORDS], default='all')
    parser.add_argument('--workers', type=int, default=3)
    args = parser.parse_args()
    for name, rid in RECORDS.items():
        if args.dataset not in ('all', name):
            continue
        metadata = ROOT / 'data/metadata' / (rid + '.json')
        metadata.parent.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen('https://zenodo.org/api/records/' + rid, timeout=90) as r:
            record = json.load(r)
        metadata.write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding='utf-8')
        folder = ROOT / 'data/raw' / name
        folder.mkdir(parents=True, exist_ok=True)
        with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as executor:
            list(executor.map(lambda item: acquire(item, folder), record['files']))
        manifest = [{'file': p.name, 'bytes': p.stat().st_size, 'sha256': digest(p, 'sha256')} for p in sorted(folder.iterdir()) if not p.name.endswith('.part')]
        (metadata.parent / (name + '_checksums.json')).write_text(json.dumps(manifest, indent=2), encoding='utf-8')

if __name__ == '__main__':
    main()
