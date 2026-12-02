"""Dataverse fixed-version acquisition with genuine returned IDs and byte checks."""
from .common import *
import requests, concurrent.futures, zipfile
BASE='https://entrepot.recherche.data.gouv.fr'
def acquire(offline=False,budget=10,selection='all'):
    init();rows=[];registry=[]
    for source in ['field','experiment']:
        meta=OUT/'sources'/f'{source}.json'
        if not meta.exists():
            if offline:raise FileNotFoundError(meta)
            u=BASE+'/api/datasets/:persistentId/?persistentId='+config()['sources'][source];r=requests.get(u,timeout=60);r.raise_for_status();dump(meta,r.json())
        j=json.loads(meta.read_text(encoding='utf8'));v=j['data']['latestVersion'];folder=OUT/'sources'/source;folder.mkdir(exist_ok=True)
        if (v['versionNumber'],v['versionMinorNumber'])!=(1,0):raise ValueError('Frozen source version is 1.0; retrieve the pinned source record/file manifest rather than silently using latest')
        registry.append(dict(source_id=source,doi=config()['sources'][source],version=str(v['versionNumber'])+'.'+str(v['versionMinorNumber']),release=v['releaseTime'],license=v['license']['name'],status='VERIFIED_METADATA',metadata_sha256=sha(meta)))
        for item in v['files']:
            f=item['dataFile'];rows.append(dict(source_id=source,file_id=f['id'],filename=f['filename'],expected_bytes=f.get('originalFileSize',f['filesize']),repository_ingested_bytes=f['filesize'],original_filename=f.get('originalFileName',f['filename']),content_type=f['contentType'],checksum_type=f['checksum']['type'],checksum=f['checksum']['value'],path=str((folder/f['filename']).relative_to(OUT)),url=BASE+'/api/access/datafile/'+str(f['id'])+'?format=original',license=v['license']['name'],source_version=registry[-1]['version'],restricted=item['restricted']))
    required=sum(r['expected_bytes'] for r in rows)
    if required>budget*1e9:raise ValueError(f'Core acquisition {required} exceeds declared resource budget')
    def one(row):
        p=OUT/row['path'];valid=p.exists() and p.stat().st_size==row['expected_bytes'] and sha(p,row['checksum_type'].lower())==row['checksum']
        attempts=[]
        if not valid and not offline and (selection=='all' or row['content_type'].startswith('text/')):
            for trial in range(3):
                try:
                    with requests.get(row['url'],stream=True,timeout=(30,180)) as r:
                        attempts.append(dict(url=row['url'],http_status=r.status_code,trial=trial+1));r.raise_for_status()
                        with p.with_suffix(p.suffix+'.part').open('wb') as stream:
                            for b in r.iter_content(1024*1024):stream.write(b)
                    part=p.with_suffix(p.suffix+'.part')
                    if part.stat().st_size!=row['expected_bytes'] or sha(part,row['checksum_type'].lower())!=row['checksum']:raise ValueError('Repository byte/checksum mismatch')
                    part.replace(p);valid=True;break
                except Exception as e:attempts.append(dict(trial=trial+1,error=repr(e)))
        row.update(status='VERIFIED_FILE' if valid else 'ACCESS_BLOCKED',local_sha256=sha(p) if valid else None,local_bytes=p.stat().st_size if valid else 0)
        dump(OUT/'logs'/f'download_{row["file_id"]}.json',dict(attempts=attempts,**row));print('SOURCE_FILE',row['source_id'],row['file_id'],row['status'],flush=True)
        return row
    import os
    with concurrent.futures.ThreadPoolExecutor(max_workers=int(os.environ.get('HYDROFLOW_WORKERS',config()['workers']))) as ex:rows=list(ex.map(one,rows))
    table(OUT/'metadata/source_file_inventory.parquet',rows);table(OUT/'metadata/source_registry.csv',registry);table(OUT/'metadata/source_license_registry.csv',registry)
    listings=[]
    for row in rows:
        if row['status']=='VERIFIED_FILE' and row['filename'].endswith('.zip'):
            with zipfile.ZipFile(OUT/row['path']) as z:
                for m in z.infolist():listings.append(dict(archive=row['filename'],member=m.filename,bytes=m.file_size,compressed_bytes=m.compress_size,crc=m.CRC))
    table(OUT/'metadata/field_archive_members.csv',listings)
    dump(OUT/'reports/source_acquisition_report.json',dict(files=len(rows),verified=sum(r['status']=='VERIFIED_FILE' for r in rows),downloaded_bytes=sum(r['local_bytes'] for r in rows),archives_not_permanently_decoded=True))
    return rows
if __name__=='__main__':acquire(selection='tables' if '--tables' in sys.argv else 'all')
