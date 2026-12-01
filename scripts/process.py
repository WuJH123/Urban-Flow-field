"""Lossless source retention, native-resolution previews and frame-level QC."""
import argparse
import csv
import hashlib
import json
import zipfile
import subprocess
import concurrent.futures
from pathlib import Path
import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]

def save(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2, allow_nan=False), encoding='utf-8')

def extract(archive, destination):
    destination.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(archive) as z:
        for info in z.infolist():
            target = (destination / info.filename).resolve()
            if not target.is_relative_to(destination.resolve()):
                raise ValueError('Unsafe archive member: ' + info.filename)
            if (info.external_attr >> 16) & 0o170000 == 0o120000:
                raise ValueError('Archive symlinks unsupported')
        if z.testzip() is not None:
            raise ValueError('Archive CRC failure')
        z.extractall(destination)

def references():
    for path in sorted((ROOT / 'data/raw/leitao').glob('*.txt')):
        out = ROOT / 'outputs/references' / (path.stem + '.csv')
        out.parent.mkdir(parents=True, exist_ok=True)
        with path.open(encoding='utf-8-sig') as f, out.open('w', newline='', encoding='utf-8') as g:
            writer = csv.DictWriter(g, fieldnames=['time_s', 'bulk_velocity_m_s', 'water_depth_m', 'published_ssiv_m_s', 'reference_scope', 'quality_flag', 'source_row'])
            writer.writeheader()
            for i, row in enumerate(csv.DictReader(f), 2):
                def value(key, scale=1):
                    v = (row.get(key) or '').strip()
                    return float(v) * scale if v else ''
                writer.writerow(dict(time_s=value('t_s'), bulk_velocity_m_s=value('RefV_m/s'), water_depth_m=value('RefWD_mm', .001), published_ssiv_m_s=value('SSIVV_m/s'), reference_scope='bulk_sensor_not_dense_surface_truth', quality_flag='alignment_and_sensor_validity_unverified', source_row=i))

def synthetic_references():
    files = sorted((ROOT / 'data/extracted/bodart').rglob('ref_vel[0-9][0-9][0-9][0-9].dat'))
    if not files:
        return
    arrays = [np.loadtxt(p, skiprows=1) for p in files]
    xy = arrays[0][:, :2]
    if any(a.shape != arrays[0].shape or not np.array_equal(a[:, :2], xy) for a in arrays):
        raise ValueError('Reference grids differ')
    folder = ROOT / 'outputs/references'
    folder.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(folder / 'bodart_world_vectors.npz', xy_m=xy, velocity_m_s=np.stack([a[:, 2:4] for a in arrays]), valid=np.stack([np.isfinite(a[:, 2:4]).all(axis=1) for a in arrays]), source_index=np.array([int(p.stem[-4:]) for p in files]))
    save(folder / 'bodart_world_vectors.json', dict(columns=['X', 'Y', 'vx', 'vy'], units=['m', 'm', 'm/s', 'm/s'], layout='velocity[source_index, original_point_order, component]', sources=[p.relative_to(ROOT).as_posix() for p in files], reference_type='simulation_interpolated_on_author_grid', temporal_alignment='source_index_preserved; video_time_mapping_requires_verification', spatial_interpolation='none_added', camera_files=[p.relative_to(ROOT).as_posix() for p in (ROOT/'data/extracted/bodart').rglob('*ref_blender*.dat')]))

def video(path, sample_every, resume=False):
    relative = path.relative_to(ROOT).as_posix()
    uid = path.stem + '_' + hashlib.sha256(relative.encode()).hexdigest()[:10]
    out = ROOT / 'outputs/sequences' / uid
    out.mkdir(parents=True, exist_ok=True)
    if resume and (out/'sequence.json').exists():
        cached = json.loads((out/'sequence.json').read_text(encoding='utf-8'))
        if cached.get('source') == relative and cached.get('sample_every') == sample_every:
            with (out/'frames.csv').open(encoding='utf-8') as f:
                cached_rows = list(csv.DictReader(f))
            if len(cached_rows) == cached['decoded_frames'] and all((out/r['sample_path']).exists() for r in cached_rows if r['sample_path']):
                print('RESUMED', uid, flush=True)
                return cached
    cap = cv2.VideoCapture(str(path))
    if not cap.isOpened():
        raise RuntimeError('Cannot open ' + str(path))
    fps = float(cap.get(cv2.CAP_PROP_FPS))
    if not np.isfinite(fps) or fps <= 0:
        raise ValueError('Invalid FPS ' + str(path))
    reported = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    source_width, source_height = width, height
    decoder = None
    error_log = None
    timestamps = None
    if 'data/raw/leitao/' in relative:
        cap.release()
        # These source AVIs contain invalid leading packets. ffmpeg continues past
        # them; passthrough mode avoids manufacturing duplicate frames.
        error_log = (out/'decoder.log').open('wb')
        width, height = 320, round(source_height * 320 / source_width)
        decoder = subprocess.Popen(['ffmpeg', '-v', 'warning', '-y', '-i', str(path), '-map', '0:v:0', '-an', '-vf', f'scale={width}:{height}', '-vsync', '0', '-f', 'rawvideo', '-pix_fmt', 'bgr24', 'pipe:1', '-map', '0:v:0', '-an', '-vf', f'select=not(mod(n\\,{sample_every}))', '-vsync', '0', '-threads', '1', '-start_number', '0', str(out/'sample_%08d.png')], stdout=subprocess.PIPE, stderr=error_log)
        probe = subprocess.run(['ffprobe','-v','error','-select_streams','v:0','-show_entries','frame=best_effort_timestamp_time','-of','json',str(path)], capture_output=True, check=True)
        timestamps = [float(f['best_effort_timestamp_time']) if 'best_effort_timestamp_time' in f else None for f in json.loads(probe.stdout)['frames']]
    rows = 0
    previous = None
    with (out / 'frames.csv').open('w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(['frame_index', 'nominal_time_s', 'decoder_time_s', 'mean_luma', 'laplacian_variance', 'dark_fraction', 'bright_fraction', 'mean_abs_difference', 'quality_bits', 'sample_path'])
        while True:
            if decoder is None:
                ok, frame = cap.read()
            else:
                raw = decoder.stdout.read(width * height * 3)
                if raw and len(raw) != width * height * 3:
                    raise IOError('Truncated raw decoder output')
                ok = bool(raw)
                frame = np.frombuffer(raw, np.uint8).reshape(height,width,3) if ok else None
            if not ok:
                break
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            # QC uses downscaled copies only; exported samples retain source resolution.
            small = cv2.resize(gray, (min(320, gray.shape[1]), max(1, round(gray.shape[0] * min(320, gray.shape[1]) / gray.shape[1]))))
            mean = float(small.mean()); blur = float(cv2.Laplacian(small, cv2.CV_64F).var())
            dark = float((small < 8).mean()); bright = float((small > 247).mean())
            diff = float(np.abs(small.astype(float) - previous).mean()) if previous is not None else ''
            bits = (1 if blur < 10 else 0) | (2 if dark > .5 else 0) | (4 if bright > .25 else 0) | (8 if diff != '' and diff < .01 else 0)
            sample = ''
            if rows % sample_every == 0:
                if decoder is not None:
                    sample = f'sample_{rows // sample_every:08d}.png'
                else:
                    sample = f'frame_{rows:08d}.png'
                    encoded_ok, encoded = cv2.imencode('.png', frame)
                    if not encoded_ok:
                        raise IOError('Image export failed')
                    encoded.tofile(out / sample)
            decoder_time = timestamps[rows] if timestamps is not None and rows < len(timestamps) else cap.get(cv2.CAP_PROP_POS_MSEC)/1000 if decoder is None else None
            writer.writerow([rows, rows/fps, decoder_time, mean, blur, dark, bright, diff, bits, sample])
            previous = small.astype(float)
            height, width = gray.shape
            rows += 1
    cap.release()
    if decoder is not None:
        decoder.stdout.close()
        code = decoder.wait()
        error_log.close()
        if code:
            raise RuntimeError('FFmpeg failed; see ' + str(out/'decoder.log'))
        if len(timestamps) != rows:
            raise ValueError('Decoded frame/timestamp count mismatch')
    if rows == 0:
        raise ValueError('No decoded frames: ' + str(path))
    width, height = source_width, source_height
    meta = dict(sequence_id=uid, source=relative, fps=fps, width=width, height=height, decoded_frames=rows, reported_frames=reported, decode_count_matches=rows == reported, time_basis='nominal_index_divided_by_fps; decoder timestamp also retained', sample_every=sample_every, spatial_calibration='pending_source_mapping', reference_status='bulk_only' if 'leitao' in relative else 'synthetic_reference_pending_mapping', dense_metric_ground_truth_ready=False, quality_bits={'1':'low_texture_or_blur', '2':'mostly_dark', '4':'saturation', '8':'possible_duplicate'}, quality_thresholds='heuristic screening, not calibrated confidence', camera_motion='not_estimated', water_mask='not_annotated')
    if timestamps is not None:
        valid_times = np.array([t for t in timestamps if t is not None])
        meta['timestamp_missing_count'] = sum(t is None for t in timestamps)
        meta['timestamp_gap_count'] = int(np.sum(np.diff(valid_times) > 1.5/fps))
        meta['timestamp_nonincreasing_count'] = int(np.sum(np.diff(valid_times) <= 0))
        meta['timestamp_start_s'] = float(valid_times[0]) if len(valid_times) else None
        meta['timestamp_end_s'] = float(valid_times[-1]) if len(valid_times) else None
    save(out / 'sequence.json', meta)
    print('PROCESSED', uid, rows, flush=True)
    return meta

def main():
    p = argparse.ArgumentParser()
    p.add_argument('--sample-every', type=int, default=300)
    p.add_argument('--skip-extract', action='store_true')
    p.add_argument('--resume', action='store_true', help='Reuse completed sequence products from these pinned inputs')
    p.add_argument('--workers', type=int, default=2)
    args = p.parse_args()
    if args.sample_every < 1:
        p.error('--sample-every must be positive')
    for rid, name in [('1256007', 'leitao'), ('6956608', 'bodart')]:
        record = json.loads((ROOT/'data/metadata'/f'{rid}.json').read_text(encoding='utf-8'))
        missing = [f['key'] for f in record['files'] if not (ROOT/'data/raw'/name/f['key']).exists()]
        if missing:
            raise RuntimeError('Download not complete: ' + ', '.join(missing))
    if not args.skip_extract:
        for archive in sorted((ROOT / 'data/raw/bodart').glob('*.zip')):
            extract(archive, ROOT / 'data/extracted/bodart' / archive.stem)
    references()
    synthetic_references()
    sources = list((ROOT / 'data/raw/leitao').glob('*.avi'))
    sources += [p for p in (ROOT / 'data/extracted/bodart').rglob('*') if p.suffix.lower() in {'.avi', '.mp4', '.mov'}]
    if not sources:
        raise RuntimeError('No source videos; run download.py first')
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
        results = list(pool.map(lambda path: video(path, args.sample_every, args.resume), sorted(sources)))
    save(ROOT / 'outputs/catalog.json', results)
    inventory = [{'path': p.relative_to(ROOT).as_posix(), 'bytes': p.stat().st_size} for p in (ROOT / 'data/extracted/bodart').rglob('*') if p.is_file()]
    save(ROOT / 'outputs/bodart_inventory.json', inventory)

if __name__ == '__main__':
    main()
