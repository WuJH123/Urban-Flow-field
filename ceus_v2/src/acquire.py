"""Public metadata first; never log bearer tokens or bulk-download video archives."""
from .common import *
import requests,concurrent.futures,re

def fetch(url,p,params=None,offline=False,headers=None):
    p=Path(p)
    if p.exists() and p.stat().st_size:return p
    if offline:raise FileNotFoundError(p)
    p.parent.mkdir(parents=True,exist_ok=True);attempts=[]
    for trial in range(2):
        try:
            r=requests.get(url,params=params,headers=headers,timeout=(15,60));attempts.append(dict(request_url=r.url,http_status=r.status_code,bytes=len(r.content),attempt=trial+1));dump(p.with_suffix(p.suffix+'.http.json'),attempts);r.raise_for_status();p.write_bytes(r.content);return p
        except requests.RequestException as e:attempts.append(dict(attempt=trial+1,error_type=type(e).__name__));dump(p.with_suffix(p.suffix+'.http.json'),attempts)
    raise RuntimeError('Public access failed: '+url)

def run(offline=False):
    init();sources={
        'tweed_doi':('https://api.datacite.org/dois/10.5285/c5563ca5-60b9-475b-a4a4-c2d6209674ea',None),
        'tweed_landing':('https://catalogue.ceh.ac.uk/documents/c5563ca5-60b9-475b-a4a4-c2d6209674ea',None),
        'vgc2020':('https://entrepot.recherche.data.gouv.fr/api/datasets/:persistentId/',dict(persistentId='doi:10.57745/KVNIHX')),
        'fagour':('https://entrepot.recherche.data.gouv.fr/api/datasets/:persistentId/',dict(persistentId='doi:10.57745/IEQVN6')),
        'bfhgo3':('https://entrepot.recherche.data.gouv.fr/api/datasets/:persistentId/',dict(persistentId='doi:10.57745/BFHGO3')),
        'liege':('https://zenodo.org/api/records/5254164',None),
        'bodart_requested':('https://zenodo.org/api/records/6257391',None),
        'bodart_historical':('https://zenodo.org/api/records/6956608',None),
        'usgs_doi':('https://api.datacite.org/dois/10.5066/P13RF37Q',None),
        'ceus_guide':('https://www.sciencedirect.com/journal/computers-environment-and-urban-systems/about/guide-for-authors',None)}
    def one(item):
        name,(u,params)=item;p=DATA/'metadata'/(name+('.html' if name.endswith(('landing','guide')) else '.json'))
        try:fetch(u,p,params,offline);status='METADATA_FETCHED'
        except Exception as e:status='ACCESS_BLOCKED'
        row=dict(source_id=name,url=u,local_path=str(p),status=status,sha256=sha(p) if p.exists() else None);print('PRIMARY_SOURCE',name,status,flush=True);return row
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as ex:rows=list(ex.map(one,sources.items()))
    table(OUT/'data_registry/metadata_access_registry.csv',rows)
if __name__=='__main__':run('--offline' in __import__('sys').argv)
