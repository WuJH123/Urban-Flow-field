from .common import *
from .acquire import fetch
import requests,concurrent.futures,hashlib,re,urllib.parse

def stream_file(url,path,expected_bytes=None,checksum=None,algorithm='md5',headers=None):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    if path.exists() and (expected_bytes is None or path.stat().st_size==expected_bytes):
        if checksum:
            h=hashlib.new(algorithm)
            with path.open('rb') as f:
                for block in iter(lambda:f.read(2**20),b''):h.update(block)
            if h.hexdigest().lower()!=checksum.lower():raise ValueError('Existing cache repository checksum mismatch')
        return path
    with requests.get(url,stream=True,headers=headers,timeout=(20,120)) as r:
        dump(path.with_suffix(path.suffix+'.http.json'),dict(url=r.url,status=r.status_code,content_type=r.headers.get('Content-Type'),expected_bytes=expected_bytes));r.raise_for_status();part=path.with_suffix(path.suffix+'.part');h=hashlib.new(algorithm);size=0
        with part.open('wb') as f:
            for block in r.iter_content(2**20):f.write(block);h.update(block);size+=len(block)
    if expected_bytes is not None and size!=expected_bytes:raise ValueError('Download size mismatch')
    if checksum and h.hexdigest().lower()!=checksum.lower():raise ValueError('Repository checksum mismatch')
    part.replace(path);return path

def run(offline=False):
    init();rows=[];jobs=[]
    for source in ['fagour','vgc2020']:
        j=json.loads((DATA/'metadata'/f'{source}.json').read_text(encoding='utf8'));v=j['data']['latestVersion']
        for item in v['files']:
            f=item['dataFile'];p=DATA/source/f['filename'];url='https://entrepot.recherche.data.gouv.fr/api/access/datafile/'+str(f['id'])+'?format=original';jobs.append(dict(dataset_id=source,file_name=f['filename'],file_id=f['id'],expected_bytes=f.get('originalFileSize',f['filesize']),checksum=f['checksum']['value'],algorithm=f['checksum']['type'].lower(),path=p,url=url,license=v['license']['name'],version=f"{v['versionNumber']}.{v['versionMinorNumber']}"))
    def one(row):
        try:
            p=Path(row['path'])
            if offline and not p.exists():raise FileNotFoundError(p)
            stream_file(row['url'],p,row['expected_bytes'],row['checksum'],row['algorithm']);row.update(status='DOWNLOADED_VERIFIED',sha256=sha(p))
        except Exception as e:row.update(status='ACCESS_BLOCKED',reason=type(e).__name__)
        print('SOURCE_FILE',row['dataset_id'],row['file_name'],row['status'],flush=True);return {**row,'path':str(row['path'])}
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as ex:rows=list(ex.map(one,jobs))
    table(OUT/'data_registry/new_raw_files.csv',rows)
if __name__=='__main__':run('--offline' in __import__('sys').argv)
